package main

import (
	"bytes"
	"context"
	"encoding/binary"
	"fmt"
	"net"
	"net/http"
	"net/netip"
	"os"
	"regexp"
	"sync/atomic"
	"time"

	"github.com/coder/websocket"
	"golang.zx2c4.com/wireguard/conn"
	"golang.zx2c4.com/wireguard/device"
)

const (
	relayURL  = "wss://sedasanj.ir/v1/ingest/module/voice/relay"
	maxPacket = 2048
	probeWait = 3 * time.Second
)

var bearer = regexp.MustCompile(`^[A-Za-z0-9._~+/-]+=*$`)

func validToken(s string) bool {
	return len(s) <= 2048 && (s == "" || bearer.MatchString(s))
}

func validPacket(p []byte) bool {
	if len(p) < 4 || len(p) > maxPacket {
		return false
	}
	switch binary.LittleEndian.Uint32(p) {
	case device.MessageInitiationType:
		return len(p) == device.MessageInitiationSize
	case device.MessageResponseType:
		return len(p) == device.MessageResponseSize
	case device.MessageCookieReplyType:
		return len(p) == device.MessageCookieReplySize
	case device.MessageTransportType:
		return len(p) >= device.MessageTransportSize
	}
	return false
}

// WireGuard adopts this endpoint only after authenticating the incoming packet.
type pathEndpoint struct {
	*conn.StdNetEndpoint
	udp bool
}

type outboundBind struct {
	conn.Bind
	remote netip.AddrPort
	token  *atomic.Value
	active atomic.Pointer[transport]
}

type datagram struct {
	data []byte
	udp  bool
}

type transport struct {
	ctx    context.Context
	cancel context.CancelFunc
	out    chan datagram
	in     chan datagram
}

func (*outboundBind) BatchSize() int { return 1 }

func (b *outboundBind) Open(port uint16) ([]conn.ReceiveFunc, uint16, error) {
	if port != 0 {
		return nil, 0, errTunnel
	}
	ctx, cancel := context.WithCancel(context.Background())
	t := &transport{ctx, cancel, make(chan datagram, 32), make(chan datagram, 32)}
	if !b.active.CompareAndSwap(nil, t) {
		cancel()
		return nil, 0, conn.ErrBindAlreadyOpen
	}
	go t.run(b.token, dialUDP, dialRelay)
	receive := func(bufs [][]byte, sizes []int, eps []conn.Endpoint) (int, error) {
		select {
		case <-ctx.Done():
			return 0, net.ErrClosed
		case p := <-t.in:
			sizes[0] = copy(bufs[0], p.data)
			eps[0] = &pathEndpoint{&conn.StdNetEndpoint{AddrPort: b.remote}, p.udp}
			return 1, nil
		}
	}
	return []conn.ReceiveFunc{receive}, 0, nil
}

func (b *outboundBind) Close() error {
	if t := b.active.Swap(nil); t != nil {
		t.cancel()
	}
	return nil
}

func (b *outboundBind) Send(bufs [][]byte, ep conn.Endpoint) error {
	t := b.active.Load()
	if t == nil || ep == nil || ep.DstToString() != b.remote.String() {
		return errTunnel
	}
	path, tagged := ep.(*pathEndpoint)
	for _, buf := range bufs {
		if !validPacket(buf) {
			return errTunnel
		}
		select {
		case t.out <- datagram{bytes.Clone(buf), tagged && path.udp}:
		default:
			return errTunnel
		}
	}
	return nil
}

func dialUDP(parent context.Context) *net.UDPConn {
	ctx, cancel := context.WithTimeout(parent, 3*time.Second)
	defer cancel()
	ips, _ := net.DefaultResolver.LookupNetIP(ctx, "ip4", "voice.sedasanj.ir")
	for _, ip := range ips {
		ip = ip.Unmap()
		if ip.IsGlobalUnicast() && !ip.IsPrivate() {
			c, err := net.DialUDP("udp4", nil, net.UDPAddrFromAddrPort(netip.AddrPortFrom(ip, 51820)))
			if err == nil {
				return c
			}
		}
	}
	return nil
}

func dialRelay(ctx context.Context, token string) *websocket.Conn {
	if token == "" || !validToken(token) {
		return nil
	}
	ctx, cancel := context.WithTimeout(ctx, 6*time.Second)
	defer cancel()
	c, _, err := websocket.Dial(ctx, relayURL, &websocket.DialOptions{
		HTTPClient: &http.Client{
			Transport:     &http.Transport{MaxResponseHeaderBytes: 16 << 10, DisableKeepAlives: true},
			CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
		},
		HTTPHeader: http.Header{"Authorization": {"Bearer " + token}},
	})
	if err != nil {
		return nil
	}
	c.SetReadLimit(maxPacket)
	return c
}

func (t *transport) readUDP(c *net.UDPConn, failed chan<- *net.UDPConn) {
	var buf [maxPacket + 1]byte
	for {
		n, err := c.Read(buf[:])
		if err != nil {
			select {
			case failed <- c:
			case <-t.ctx.Done():
			}
			return
		}
		if validPacket(buf[:n]) {
			select {
			case t.in <- datagram{bytes.Clone(buf[:n]), true}:
			case <-t.ctx.Done():
				return
			}
		}
	}
}

func (t *transport) readRelay(c *websocket.Conn, failed chan<- *websocket.Conn) {
	for {
		kind, p, err := c.Read(t.ctx)
		if err != nil || kind != websocket.MessageBinary || !validPacket(p) {
			select {
			case failed <- c:
			case <-t.ctx.Done():
			}
			return
		}
		select {
		case t.in <- datagram{p, false}:
		case <-t.ctx.Done():
			return
		}
	}
}

// Only an initiation starts a timer. WireGuard sends counter zero after
// installing a new keypair; ordinary traffic cannot confirm a rekey.
type probe struct {
	init  []byte
	until time.Time
}

func (p *probe) start(packet []byte, now time.Time) {
	p.init, p.until = packet, now.Add(probeWait)
}

func (p *probe) confirmed(packet []byte, fromUDP bool) bool {
	return p.init != nil && fromUDP && packet[0] == device.MessageTransportType &&
		binary.LittleEndian.Uint64(packet[8:16]) == 0
}

func (t *transport) run(token *atomic.Value, openUDP func(context.Context) *net.UDPConn, openRelay func(context.Context, string) *websocket.Conn) {
	udpFailed := make(chan *net.UDPConn)
	wsFailed := make(chan *websocket.Conn)
	udpReady := make(chan *net.UDPConn)
	wsReady := make(chan *websocket.Conn)
	var udp *net.UDPConn
	var ws *websocket.Conn
	var pending probe
	var fallback, dialing, resolving, relayRetry bool
	var retry, resolve, ping, relayDeadline time.Time
	backoff := time.Second
	tick := time.NewTicker(250 * time.Millisecond)
	defer tick.Stop()
	defer func() {
		if udp != nil {
			udp.Close()
		}
		if ws != nil {
			ws.CloseNow()
		}
	}()
	resetWS := func() {
		relayDeadline = time.Time{}
		if ws != nil {
			ws.CloseNow()
			ws = nil
		}
		if backoff == time.Second {
			fmt.Fprintln(os.Stderr, "VOICE_RELAY: check TLS access to sedasanj.ir:443 and renew the relay lease")
		}
		retry = time.Now().Add(backoff)
		backoff = min(15*time.Second, backoff*2)
	}
	writeWS := func(data []byte) {
		ctx, cancel := context.WithTimeout(t.ctx, time.Second)
		defer cancel()
		if ws.Write(ctx, websocket.MessageBinary, data) != nil {
			resetWS()
		} else if data[0] == device.MessageInitiationType && relayDeadline.IsZero() {
			relayDeadline = time.Now().Add(12 * time.Second)
		}
	}
	for {
		now := time.Now()
		if udp == nil && !resolving && !now.Before(resolve) {
			resolving = true
			go func() {
				c := openUDP(t.ctx)
				select {
				case udpReady <- c:
				case <-t.ctx.Done():
					if c != nil {
						c.Close()
					}
				}
			}()
		}
		if pending.init != nil && !now.Before(pending.until) {
			// If only the UDP return path is blocked, the gateway already
			// consumed this initiation. Send the next fresh one via WSS only.
			fallback, relayRetry = true, true
			if ws != nil {
				writeWS(pending.init)
				pending = probe{}
			}
		}
		if ws != nil && !relayDeadline.IsZero() && now.After(relayDeadline) {
			resetWS()
		}
		credential := token.Load().(string)
		if ws != nil && credential == "" {
			resetWS()
		}
		if fallback && credential != "" && ws == nil && !dialing && !now.Before(retry) {
			dialing = true
			go func() {
				c := openRelay(t.ctx, credential)
				select {
				case wsReady <- c:
				case <-t.ctx.Done():
					if c != nil {
						c.CloseNow()
					}
				}
			}()
		}
		select {
		case <-t.ctx.Done():
			return
		case <-tick.C:
			if ws != nil && now.After(ping) {
				backoff = time.Second
				ping = now.Add(20 * time.Second)
				go func(c *websocket.Conn) {
					ctx, cancel := context.WithTimeout(t.ctx, 5*time.Second)
					defer cancel()
					if c.Ping(ctx) != nil {
						c.CloseNow()
					}
				}(ws)
			}
		case udp = <-udpReady:
			resolving = false
			resolve = time.Now().Add(10 * time.Second)
			if udp != nil {
				go t.readUDP(udp, udpFailed)
				if pending.init != nil {
					udp.SetWriteDeadline(time.Now().Add(time.Second))
					if _, err := udp.Write(pending.init); err != nil {
						fallback = true
					}
				}
			} else {
				fallback = true
			}
		case c := <-udpFailed:
			if c == udp {
				udp.Close()
				udp = nil
			}
		case c := <-wsReady:
			dialing = false
			if !fallback || token.Load().(string) == "" {
				if c != nil {
					c.CloseNow()
				}
			} else if c == nil {
				resetWS()
			} else {
				ws = c
				ping = time.Now().Add(20 * time.Second)
				go t.readRelay(ws, wsFailed)
				if pending.init != nil {
					writeWS(pending.init)
					pending = probe{}
				}
			}
		case c := <-wsFailed:
			if c == ws {
				resetWS()
			}
		case p := <-t.out:
			if p.data[0] == device.MessageTransportType && binary.LittleEndian.Uint64(p.data[8:16]) == 0 {
				relayDeadline = time.Time{}
				relayRetry = false
			}
			if pending.confirmed(p.data, p.udp) && udp != nil {
				pending, fallback, relayRetry = probe{}, false, false
				if ws != nil {
					ws.CloseNow()
					ws = nil
				}
			}
			init := p.data[0] == device.MessageInitiationType
			if init {
				if relayRetry && ws != nil {
					relayRetry = false
					writeWS(p.data)
					continue
				}
				pending.start(p.data, time.Now())
			}
			if udp != nil && (init || ws == nil) {
				udp.SetWriteDeadline(time.Now().Add(time.Second))
				if _, err := udp.Write(p.data); err == nil {
					continue
				}
				udp.Close()
				udp = nil
				fallback = true
			}
			if ws != nil {
				if init {
					pending = probe{}
				}
				writeWS(p.data)
			}
		}
	}
}
