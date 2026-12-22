package main

import (
	"bytes"
	"context"
	"net"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
	"time"

	"github.com/coder/websocket"
	"golang.zx2c4.com/wireguard/device"
)

func TestPacketValidation(t *testing.T) {
	for _, n := range []int{0, 3, 31, maxPacket + 1} {
		p := make([]byte, n)
		if n > 0 {
			p[0] = device.MessageTransportType
		}
		if validPacket(p) {
			t.Fatalf("invalid length %d", n)
		}
	}
	p := make([]byte, device.MessageInitiationSize)
	p[0] = device.MessageInitiationType
	if !validPacket(p) || validPacket(p[:len(p)-1]) {
		t.Fatal("bad initiation length check")
	}
	p[1] = 1
	if validPacket(p) {
		t.Fatal("reserved bits accepted")
	}
}

func TestFallbackAndRecovery(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 12*time.Second)
	defer cancel()
	server, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1)})
	if err != nil {
		t.Fatal(err)
	}
	defer server.Close()
	client, err := net.DialUDP("udp4", nil, server.LocalAddr().(*net.UDPAddr))
	if err != nil {
		t.Fatal(err)
	}
	defer client.Close()
	frames := make(chan []byte, 4)
	relay := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		c, err := websocket.Accept(w, r, nil)
		if err != nil {
			return
		}
		defer c.CloseNow()
		for {
			kind, data, err := c.Read(ctx)
			if err != nil || kind != websocket.MessageBinary {
				return
			}
			frames <- data
		}
	}))
	defer relay.Close()
	var token atomic.Value
	token.Store("initial")
	tr := &transport{ctx, cancel, make(chan datagram, 4), make(chan datagram, 4)}
	dials := make(chan string, 4)
	go tr.run(&token, func(context.Context) *net.UDPConn { return client }, func(ctx context.Context, value string) *websocket.Conn {
		dials <- value
		c, _, _ := websocket.Dial(ctx, relay.URL, nil)
		return c
	})
	readUDP := func(want []byte) {
		t.Helper()
		server.SetReadDeadline(time.Now().Add(2 * time.Second))
		var buf [maxPacket]byte
		n, _, err := server.ReadFromUDP(buf[:])
		if err != nil || !bytes.Equal(buf[:n], want) {
			t.Fatalf("unexpected UDP datagram: %v", err)
		}
	}
	init := make([]byte, device.MessageInitiationSize)
	init[0] = device.MessageInitiationType
	tr.out <- datagram{init, false}
	readUDP(init)
	keepalive := make([]byte, device.MessageTransportSize)
	keepalive[0] = device.MessageTransportType
	tr.out <- datagram{keepalive, true}
	readUDP(keepalive)
	select {
	case <-dials:
		t.Fatal("idle keepalive triggered fallback")
	case <-time.After(probeWait + time.Second):
	}
	token.Store("renewed")
	tr.out <- datagram{init, true}
	readUDP(init)
	select {
	case data := <-frames:
		if !bytes.Equal(data, init) || <-dials != "renewed" {
			t.Fatal("wrong relay packet or stale lease")
		}
	case <-ctx.Done():
		t.Fatal("no relay fallback")
	}
	tr.out <- datagram{keepalive, false}
	select {
	case data := <-frames:
		if !bytes.Equal(data, keepalive) {
			t.Fatal("relay changed packet")
		}
	case <-ctx.Done():
		t.Fatal("no binary transport frame")
	}
	tr.out <- datagram{init, false}
	readUDP(init)
	tr.out <- datagram{keepalive, true}
	readUDP(keepalive)
}
