package main

import (
	"bufio"
	"context"
	"crypto/ecdh"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/netip"
	"os"
	"sync/atomic"
	"time"

	"golang.zx2c4.com/wireguard/conn"
	"golang.zx2c4.com/wireguard/device"
	"golang.zx2c4.com/wireguard/tun/netstack"
)

const endpoint = "voice.sedasanj.ir:51820"

var (
	gateway = netip.MustParseAddr("10.203.0.1")
	loopback = netip.MustParseAddr("127.0.0.1")
	errLease = errors.New("VOICE_LEASE: check lease fields, renew before expiry or restart for peer changes")
	errTunnel = errors.New("VOICE_TUNNEL: check DNS and UDP access to voice.sedasanj.ir:51820")
)

type lease struct {
	Address   string `json:"address"`
	Gateway   string `json:"gateway"`
	Endpoint  string `json:"endpoint"`
	PublicKey string `json:"public_key"`
	Expires   int    `json:"expires_in"`
}

func (l lease) validate(key *ecdh.PrivateKey) (netip.Addr, []byte, error) {
	ip, err := netip.ParseAddr(l.Address)
	if err != nil || !netip.PrefixFrom(gateway, 16).Contains(ip) || ip == gateway ||
		l.Address == "10.203.0.0" || l.Address == "10.203.255.255" || l.Gateway != gateway.String() ||
		l.Endpoint != endpoint || l.Expires < 1 || l.Expires > 3600 || len(l.PublicKey) != 44 {
		return netip.Addr{}, nil, errLease
	}
	peer, err := base64.StdEncoding.Strict().DecodeString(l.PublicKey)
	if err != nil || len(peer) != 32 {
		return netip.Addr{}, nil, errLease
	}
	pub, err := ecdh.X25519().NewPublicKey(peer)
	if err != nil || pub.Equal(key.PublicKey()) {
		return netip.Addr{}, nil, errLease
	}
	if _, err = key.ECDH(pub); err != nil {
		return netip.Addr{}, nil, errLease
	}
	return ip, peer, nil
}

// Use a connected outbound socket instead of WireGuard's wildcard UDP listeners.
type outboundBind struct {
	conn.Bind
	remote netip.AddrPort
	socket atomic.Pointer[net.UDPConn]
}

func (*outboundBind) BatchSize() int { return 1 }

func (b *outboundBind) Open(port uint16) ([]conn.ReceiveFunc, uint16, error) {
	if port != 0 {
		return nil, 0, errTunnel
	}
	c, err := net.DialUDP("udp4", nil, net.UDPAddrFromAddrPort(b.remote))
	if err != nil {
		return nil, 0, err
	}
	if !b.socket.CompareAndSwap(nil, c) {
		c.Close()
		return nil, 0, conn.ErrBindAlreadyOpen
	}
	receive := func(bufs [][]byte, sizes []int, eps []conn.Endpoint) (int, error) {
		n, err := c.Read(bufs[0])
		for transientUDP(err) {
			n, err = c.Read(bufs[0])
		}
		if err != nil {
			return 0, err
		}
		sizes[0] = n
		eps[0] = &conn.StdNetEndpoint{AddrPort: b.remote}
		return 1, nil
	}
	return []conn.ReceiveFunc{receive}, c.LocalAddr().(*net.UDPAddr).AddrPort().Port(), nil
}

func (b *outboundBind) Close() error {
	if c := b.socket.Swap(nil); c != nil {
		return c.Close()
	}
	return nil
}

func (b *outboundBind) Send(bufs [][]byte, ep conn.Endpoint) error {
	c := b.socket.Load()
	if c == nil || ep.DstToString() != b.remote.String() {
		return errTunnel
	}
	for _, buf := range bufs {
		if _, err := c.Write(buf); err != nil {
			return err
		}
	}
	return nil
}

func serve(key *ecdh.PrivateKey, ip netip.Addr, peer []byte) error {
	ctx, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	ips, err := net.DefaultResolver.LookupNetIP(ctx, "ip4", "voice.sedasanj.ir")
	cancel()
	if err != nil || len(ips) == 0 || !ips[0].IsGlobalUnicast() || ips[0].IsPrivate() {
		return errTunnel
	}
	remote := netip.AddrPortFrom(ips[0].Unmap(), 51820)
	tun, stack, err := netstack.CreateNetTUN([]netip.Addr{ip}, nil, 1280)
	if err != nil {
		return errTunnel
	}
	bind := &outboundBind{Bind: conn.NewStdNetBind(), remote: remote}
	dev := device.NewDevice(tun, bind, device.NewLogger(device.LogLevelSilent, ""))
	defer dev.Close()
	config := fmt.Sprintf("private_key=%x\npublic_key=%x\nendpoint=%s\nallowed_ip=%s/32\npersistent_keepalive_interval=20\n", key.Bytes(), peer, remote, gateway)
	if dev.IpcSet(config) != nil || dev.Up() != nil {
		return errTunnel
	}
	listener, err := net.Listen("tcp4", "127.0.0.1:15063")
	if err != nil {
		return errors.New("VOICE_LISTEN: free TCP 127.0.0.1:15063 and restart")
	}
	defer listener.Close()
	slots := make(chan struct{}, 8)
	for {
		local, err := listener.Accept()
		if err != nil {
			return errors.New("VOICE_ACCEPT: check file descriptor limits and restart")
		}
		select {
		case slots <- struct{}{}:
			go func() {
				defer func() { <-slots }()
				defer local.Close()
				ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
				upstream, err := stack.DialContextTCPAddrPort(ctx, netip.AddrPortFrom(gateway, 5062))
				cancel()
				if err != nil {
					fmt.Fprintln(os.Stderr, "VOICE_SIP_CONNECT: check WireGuard peer and gateway TCP 5062")
					return
				}
				defer upstream.Close()
				bridge(local, upstream, stack, ip)
			}()
		default:
			local.Close()
		}
	}
}

func run() error {
	key, err := ecdh.X25519().GenerateKey(rand.Reader)
	if err != nil {
		return errors.New("VOICE_KEY: check OS randomness and restart")
	}
	if _, err = fmt.Println(base64.StdEncoding.EncodeToString(key.PublicKey().Bytes())); err != nil {
		return errors.New("VOICE_OUTPUT: reconnect parent pipe and restart")
	}
	updates := make(chan lease)
	failed := make(chan error, 1)
	go func() {
		s := bufio.NewScanner(os.Stdin)
		s.Buffer(make([]byte, 4096), 4096)
		for s.Scan() {
			var l lease
			if json.Unmarshal(s.Bytes(), &l) != nil {
				failed <- errLease
				return
			}
			updates <- l
		}
		if s.Err() != nil {
			failed <- errLease
			return
		}
		close(updates)
	}()
	var current lease
	deadline := time.Now().Add(time.Minute)
	timer := time.NewTimer(time.Until(deadline))
	defer timer.Stop()
	for {
		select {
		case err := <-failed:
			return err
		case <-timer.C:
			return errLease
		case l, ok := <-updates:
			if !ok {
				return nil
			}
			now := time.Now()
			ip, peer, err := l.validate(key)
			ttl := time.Duration(l.Expires) * time.Second
			l.Expires = 0
			if err != nil || !now.Before(deadline) || (current.Address != "" && current != l) {
				return errLease
			}
			deadline = now.Add(ttl)
			timer.Reset(time.Until(deadline))
			if current.Address == "" {
				current = l
				go func() { failed <- serve(key, ip, peer) }()
			}
		}
	}
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
