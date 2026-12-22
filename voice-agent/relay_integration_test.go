package main

import (
	"bytes"
	"context"
	"crypto/ecdh"
	"crypto/rand"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/netip"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/coder/websocket"
	"golang.zx2c4.com/wireguard/conn"
	"golang.zx2c4.com/wireguard/device"
	"golang.zx2c4.com/wireguard/tun/netstack"
)

// Override Open only: never resolve production hosts or bind wildcard sockets.
type integrationBind struct {
	*outboundBind
	start func(*transport)
}

func (b *integrationBind) Open(uint16) ([]conn.ReceiveFunc, uint16, error) {
	ctx, cancel := context.WithCancel(context.Background())
	tr := &transport{ctx, cancel, make(chan datagram, 32), make(chan datagram, 32)}
	b.active.Store(tr)
	b.start(tr)
	return []conn.ReceiveFunc{func(bufs [][]byte, sizes []int, eps []conn.Endpoint) (int, error) {
		select {
		case <-ctx.Done():
			return 0, net.ErrClosed
		case p := <-tr.in:
			sizes[0] = copy(bufs[0], p.data)
			eps[0] = &pathEndpoint{&conn.StdNetEndpoint{AddrPort: b.remote}, p.udp}
			return 1, nil
		}
	}}, 0, nil
}

func TestWireGuardBlackholeWSSRoundTrip(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	deadline, _ := ctx.Deadline()
	blackhole, err := net.ListenUDP("udp4", net.UDPAddrFromAddrPort(netip.AddrPortFrom(loopback, 0)))
	if err != nil {
		t.Fatal(err)
	}
	defer blackhole.Close()
	remote := netip.AddrPortFrom(loopback, 51820)
	newBind := func() *outboundBind {
		return &outboundBind{Bind: conn.NewStdNetBind(), remote: remote}
	}
	server := &integrationBind{newBind(), func(*transport) {}}
	var initiation, response atomic.Bool
	relay := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.RequestURI != "/v1/ingest/module/voice/relay" || r.Header.Get("Authorization") != "Bearer fixture" || r.Header.Get("Sec-WebSocket-Protocol") != "" {
			http.Error(w, "unexpected upgrade", http.StatusBadRequest)
			return
		}
		ws, err := websocket.Accept(w, r, nil)
		if err != nil {
			return
		}
		defer ws.CloseNow()
		ws.SetReadLimit(maxPacket)
		tr := server.active.Load()
		if tr == nil {
			return
		}
		stream, stop := context.WithCancel(ctx)
		defer stop()
		go func() {
			defer stop()
			for {
				select {
				case <-stream.Done():
					return
				case p := <-tr.out:
					if p.data[0] == device.MessageResponseType {
						response.Store(true)
					}
					if ws.Write(stream, websocket.MessageBinary, p.data) != nil {
						return
					}
				}
			}
		}()
		for {
			kind, data, err := ws.Read(stream)
			if err != nil || kind != websocket.MessageBinary || !validPacket(data) {
				return
			}
			if data[0] == device.MessageInitiationType {
				initiation.Store(true)
			}
			select {
			case tr.in <- datagram{data, false}:
			case <-stream.Done():
				return
			}
		}
	}))
	defer relay.Close()
	var token atomic.Value
	token.Store("fixture")
	client := &integrationBind{newBind(), func(tr *transport) {
		go tr.run(&token, func(context.Context) *net.UDPConn {
			c, _ := net.DialUDP("udp4", nil, blackhole.LocalAddr().(*net.UDPAddr))
			return c
		}, func(ctx context.Context, value string) *websocket.Conn {
			url := "wss" + strings.TrimPrefix(relay.URL, "https") + strings.TrimPrefix(relayURL, "wss://sedasanj.ir")
			ws, _, _ := websocket.Dial(ctx, url, &websocket.DialOptions{
				HTTPClient: relay.Client(),
				HTTPHeader: http.Header{"Authorization": {"Bearer " + value}},
			})
			return ws
		})
	}}
	key := func() *ecdh.PrivateKey {
		k, err := ecdh.X25519().GenerateKey(rand.Reader)
		if err != nil {
			t.Fatal(err)
		}
		return k
	}
	start := func(bind *integrationBind, local, peer netip.Addr, own, other *ecdh.PrivateKey) *netstack.Net {
		t.Helper()
		tun, stack, err := netstack.CreateNetTUN([]netip.Addr{local}, nil, 1280)
		if err != nil {
			t.Fatal(err)
		}
		dev := device.NewDevice(tun, bind, device.NewLogger(device.LogLevelSilent, ""))
		t.Cleanup(dev.Close)
		config := fmt.Sprintf("private_key=%x\npublic_key=%x\nendpoint=%s\nallowed_ip=%s/32\n", own.Bytes(), other.PublicKey().Bytes(), remote, peer)
		if dev.IpcSet(config) != nil || dev.Up() != nil {
			t.Fatal("WireGuard setup failed")
		}
		return stack
	}
	sk, ck := key(), key()
	dst := netip.AddrPortFrom(gateway, 5062)
	listener, err := start(server, gateway, assigned, sk, ck).ListenTCPAddrPort(dst)
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	payload := []byte("tunneled TCP roundtrip")
	echo := make(chan error, 1)
	go func() {
		c, err := listener.Accept()
		if err == nil {
			defer c.Close()
			c.SetDeadline(deadline)
			_, err = io.CopyN(c, c, int64(len(payload)))
		}
		echo <- err
	}()
	stack := start(client, assigned, gateway, ck, sk)
	c, err := stack.DialContextTCPAddrPort(ctx, dst)
	if err != nil {
		t.Fatalf("TCP dial: %v (WSS initiation=%t response=%t)", err, initiation.Load(), response.Load())
	}
	defer c.Close()
	c.SetDeadline(deadline)
	if _, err := c.Write(payload); err != nil {
		t.Fatal(err)
	}
	got := make([]byte, len(payload))
	if _, err := io.ReadFull(c, got); err != nil || !bytes.Equal(got, payload) {
		t.Fatalf("TCP echo mismatch: %v", err)
	}
	if err := <-echo; err != nil {
		t.Fatal(err)
	}
	blackhole.SetReadDeadline(deadline)
	var buf [maxPacket]byte
	n, _, err := blackhole.ReadFromUDP(buf[:])
	if err != nil || !validPacket(buf[:n]) || buf[0] != device.MessageInitiationType || !initiation.Load() || !response.Load() {
		t.Fatal("missing UDP attempt or WSS handshake")
	}
}
