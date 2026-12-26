package main

import (
	"bufio"
	"crypto/ecdh"
	"crypto/rand"
	"encoding/base64"
	"fmt"
	"net"
	"net/netip"
	"strings"
	"testing"
	"time"

	"golang.zx2c4.com/wireguard/tun/netstack"
)

var assigned = netip.MustParseAddr("10.203.120.123")

func TestLease(t *testing.T) {
	key, err := ecdh.X25519().GenerateKey(rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	peer, err := ecdh.X25519().GenerateKey(rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	l := lease{assigned.String(), gateway.String(), endpoint, base64.StdEncoding.EncodeToString(peer.PublicKey().Bytes()), 60, ""}
	if ip, _, err := l.validate(key); err != nil || ip != assigned {
		t.Fatal("valid lease rejected")
	}
	for _, bad := range []func(*lease){
		func(v *lease) { v.Address = "10.204.0.2" },
		func(v *lease) { v.Address = v.Gateway },
		func(v *lease) { v.Gateway = "127.0.0.1" },
		func(v *lease) { v.Endpoint += "\n" },
		func(v *lease) { v.PublicKey = base64.StdEncoding.EncodeToString(make([]byte, 32)) },
		func(v *lease) { v.Expires = 0 },
		func(v *lease) { v.Expires = 3601 },
		func(v *lease) { v.Token = "bad\r\nHeader: value" },
		func(v *lease) { v.Token = strings.Repeat("x", 2049) },
	} {
		v := l
		bad(&v)
		if _, _, err := v.validate(key); err == nil {
			t.Fatal("invalid lease accepted")
		}
	}
}

func sdp(host string, port int) string {
	return fmt.Sprintf("v=0\r\no=- 1 1 IN IP4 %[1]s\r\ns=-\r\nc=IN IP4 %[1]s\r\nt=0 0\r\nm=audio %[2]d RTP/SAVP 0\r\na=rtcp:%[3]d IN IP4 %[1]s\r\na=crypto:1 AES_CM_128_HMAC_SHA1_80 inline:placeholder\r\n", host, port, port+1)
}

func frame(body string) string {
	return fmt.Sprintf("INVITE sip:test@127.0.0.1 SIP/2.0\r\ni: a\r\nCSeq: 1 INVITE\r\nc: application/sdp\r\nContent-Length: %d\r\n\r\n%s", len(body), body)
}

func TestStream(t *testing.T) {
	for side, tt := range []struct {
		from, to string
		port     int
	}{
		{"127.0.0.1", assigned.String(), 32198},
		{"10.203.0.1", "127.0.0.1", 11998},
	} {
		m := media{calls: make(map[string]*call), ip: assigned}
		input := frame(sdp(tt.from, tt.port))
		bye := "BYE sip:x SIP/2.0\r\nCall-ID: a\r\nCSeq: 2 BYE\r\nl: 0\r\n\r\n"
		r := bufio.NewReader(strings.NewReader("\r\n" + input + input + bye))
		want := frame(sdp(tt.to, tt.port+side*relayOffset))
		for i, expected := range []string{"\r\n", want, want, bye} {
			got, err := m.frame(r, side)
			if err != nil || got != expected {
				t.Fatalf("side %d frame %d: %v", side, i, err)
			}
		}
		if len(m.calls) != 0 {
			t.Fatal("BYE leaked mapping")
		}
	}
}

func TestReject(t *testing.T) {
	good := frame(sdp("127.0.0.1", 32000))
	for _, bad := range []string{
		strings.Replace(good, "Content-Length:", "l: 0\r\nContent-Length:", 1),
		strings.Replace(good, "Content-Length:", "l: 999999\r\nOther:", 1),
		good[:len(good)-1],
		frame(sdp("127.0.0.2", 32000)), frame(sdp("127.0.0.1", 32001)),
		frame(sdp("127.0.0.1", 32200)), frame(sdp("127.0.0.1", 10000)),
		frame(sdp("127.0.0.1", 32000) + "a=candidate:1\r\n"),
		strings.Replace(good, "RTP/SAVP", "RTP/AVPF", 1),
		strings.Replace(good, "32001", "31001", 1),
	} {
		m := media{calls: make(map[string]*call), ip: assigned}
		if _, err := m.frame(bufio.NewReader(strings.NewReader(bad)), 0); err == nil || len(m.calls) != 0 {
			t.Fatal("unsafe frame accepted")
		}
	}
}

func TestConnectedMedia(t *testing.T) {
	tun, stack, err := netstack.CreateNetTUN([]netip.Addr{assigned, gateway}, nil, 1280)
	if err != nil {
		t.Fatal(err)
	}
	defer tun.Close()
	m := media{calls: make(map[string]*call), stack: stack, ip: assigned}
	defer m.reap(1 << 62)
	local, err := net.DialUDP("udp4", net.UDPAddrFromAddrPort(netip.AddrPortFrom(loopback, 32196)), net.UDPAddrFromAddrPort(netip.AddrPortFrom(loopback, 11996+relayOffset)))
	if err != nil {
		t.Fatal(err)
	}
	defer local.Close()
	remote, err := stack.DialUDPAddrPort(netip.AddrPortFrom(gateway, 11996), netip.AddrPortFrom(assigned, 32196))
	if err != nil {
		t.Fatal(err)
	}
	defer remote.Close()
	if m.update("a", 1, mediaSignal{method: "INVITE", port: 11996}) != nil || m.update("a", 0, mediaSignal{method: "INVITE", status: 200, port: 32196}) != nil {
		t.Fatal("cannot pair media")
	}
	for _, path := range [][2]net.Conn{{local, remote}, {remote, local}} {
		path[1].SetReadDeadline(time.Now().Add(2 * time.Second))
		packet := "\x80\x00abcdefghijpayload"
		if _, err := path[0].Write([]byte(packet)); err != nil {
			t.Fatal(err)
		}
		var buf [64]byte
		n, err := path[1].Read(buf[:])
		if err != nil || string(buf[:n]) != packet {
			t.Fatalf("media not delivered: %v", err)
		}
	}
}
