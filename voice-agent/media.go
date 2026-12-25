package main

import (
	"errors"
	"net"
	"net/netip"
	"sync"
	"sync/atomic"
	"syscall"
	"time"

	"golang.zx2c4.com/wireguard/tun/netstack"
)

// Keep the proxy out of FreePBX's usual 10000-20000 RTP pool.
const relayOffset = 20000

var errMedia = errors.New("VOICE_MEDIA: check SDP ranges, port conflicts and call limits")

type relay struct {
	local, remote net.Conn
}

type call struct {
	ports [2]uint16
	pairs [2]relay
	last  atomic.Int64
}

func (c *call) close() {
	for i, p := range c.pairs {
		if p.local != nil {
			p.local.Close()
			p.remote.Close()
			c.pairs[i] = relay{}
		}
	}
}

func transientUDP(err error) bool {
	return errors.Is(err, syscall.ECONNREFUSED) || errors.Is(err, syscall.ENETUNREACH) || errors.Is(err, syscall.EHOSTUNREACH)
}

func (c *call) pump(dst, src net.Conn, rtcp bool) {
	// Forward every datagram unchanged. Asterisk validates RTP/RTCP and
	// handles NAT traversal natively; the tunnel must not drop or rewrite
	// media packets.
	var buf [65535]byte
	for {
		n, err := src.Read(buf[:])
		if err != nil {
			if transientUDP(err) {
				continue
			}
			return
		}
		if n <= 0 || n > len(buf) {
			continue
		}
		// Keep the call alive as soon as media is observed in either
		// direction, even before the peer accepts it.
		c.last.Store(time.Now().Unix())
		_, _ = dst.Write(buf[:n])
	}
}

type media struct {
	mu    sync.Mutex
	calls map[string]*call
	stack *netstack.Net
	ip    netip.Addr
}

func (m *media) remove(id string) {
	if c := m.calls[id]; c != nil {
		c.close()
		delete(m.calls, id)
	}
}

func (m *media) reap(before int64) {
	m.mu.Lock()
	defer m.mu.Unlock()
	for id, c := range m.calls {
		if c.last.Load() < before {
			m.remove(id)
		}
	}
}

func (m *media) update(id string, side int, port uint16, end, rejected bool) error {
	m.mu.Lock()
	defer m.mu.Unlock()
	c := m.calls[id]
	if end || (rejected && c != nil && c.pairs[0].local == nil) {
		m.remove(id)
		return nil
	}
	if port == 0 {
		return nil
	}
	if !validPort(side, port) {
		return errMedia
	}
	if c == nil {
		if len(m.calls) >= 100 {
			return errMedia
		}
		c = &call{}
		m.calls[id] = c
	}
	c.last.Store(time.Now().Unix())
	if c.ports[side] == port {
		return nil
	}
	c.close()
	c.ports[side] = port
	if c.ports[0] == 0 || c.ports[1] == 0 {
		return nil
	}
	// Preserve advertised ports. Both connected sockets filter the full source tuple.
	for i := range c.pairs {
		a, g := c.ports[0]+uint16(i), c.ports[1]+uint16(i)
		local, err := net.DialUDP("udp4", net.UDPAddrFromAddrPort(netip.AddrPortFrom(loopback, g+relayOffset)),
			net.UDPAddrFromAddrPort(netip.AddrPortFrom(loopback, a)))
		if err != nil {
			m.remove(id)
			return errMedia
		}
		remote, err := m.stack.DialUDPAddrPort(netip.AddrPortFrom(m.ip, a), netip.AddrPortFrom(gateway, g))
		if err != nil {
			local.Close()
			m.remove(id)
			return errMedia
		}
		c.pairs[i] = relay{local, remote}
	}
	for i, p := range c.pairs {
		go c.pump(p.local, p.remote, i == 1)
		go c.pump(p.remote, p.local, i == 1)
	}
	return nil
}

func validPort(side int, port uint16) bool {
	return port%2 == 0 && ((side == 0 && port >= 32000 && port < 32200) ||
		(side == 1 && port >= 10000 && port < 12000))
}
