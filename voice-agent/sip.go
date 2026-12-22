package main

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"net"
	"net/netip"
	"os"
	"strconv"
	"strings"
	"time"

	"golang.zx2c4.com/wireguard/tun/netstack"
)

var (
	errSIP = errors.New("VOICE_SIP: check SIP framing and Content-Length")
	errSDP = errors.New("VOICE_SDP: check single audio SDES, media address and RTP/RTCP ports")
)

func rewriteSDP(body string, side int, ip netip.Addr) (string, uint16, error) {
	from, to := loopback.String(), ip.String()
	if side == 1 {
		from, to = gateway.String(), loopback.String()
	}
	lines := strings.Split(body, "\r\n")
	var port uint16
	var audio, connection, crypto bool
	for i, line := range lines {
		if strings.ContainsAny(line, "\r\n\x00") {
			return "", 0, errSDP
		}
		f := strings.Fields(line)
		switch {
		case strings.HasPrefix(line, "m="):
			if audio || len(f) < 4 || f[0] != "m=audio" || f[2] != "RTP/SAVP" {
				return "", 0, errSDP
			}
			p, err := strconv.ParseUint(f[1], 10, 16)
			if err != nil || (p != 0 && !validPort(side, uint16(p))) {
				return "", 0, errSDP
			}
			audio, port = true, uint16(p)
			if side == 1 && port != 0 {
				f[1] = strconv.Itoa(int(port) + relayOffset)
				lines[i] = strings.Join(f, " ")
			}
		case strings.HasPrefix(line, "c="):
			if line != "c=IN IP4 "+from && line != "c=IN IP4 0.0.0.0" {
				return "", 0, errSDP
			}
			connection = true
			lines[i] = strings.Replace(line, from, to, 1)
		case strings.HasPrefix(line, "o="):
			if len(f) != 6 || f[3] != "IN" || f[4] != "IP4" || f[5] != from {
				return "", 0, errSDP
			}
			f[5] = to
			lines[i] = strings.Join(f, " ")
		case strings.HasPrefix(line, "a=rtcp:"):
			prefix := "a=rtcp:" + strconv.Itoa(int(port)+1)
			if !audio || (line != prefix && line != prefix+" IN IP4 "+from) {
				return "", 0, errSDP
			}
			if side == 1 && port != 0 {
				line = "a=rtcp:" + strconv.Itoa(int(port)+relayOffset+1) + strings.TrimPrefix(line, prefix)
			}
			lines[i] = strings.Replace(line, from, to, 1)
		case strings.HasPrefix(line, "a=crypto:"):
			crypto = crypto || (audio && len(f) >= 3 && strings.HasPrefix(f[2], "inline:"))
		case strings.HasPrefix(line, "a=candidate:"), strings.HasPrefix(line, "a=ice-"),
			strings.HasPrefix(line, "a=rtcp-mux"), strings.HasPrefix(line, "a=remote-candidates:"):
			return "", 0, errSDP
		}
	}
	if !audio || !connection || (port != 0 && !crypto) {
		return "", 0, errSDP
	}
	return strings.Join(lines, "\r\n"), port, nil
}

func (m *media) frame(r *bufio.Reader, side int) (string, error) {
	var lines []string
	var id, kind, method string
	length, index, total := -1, -1, 0
	for {
		raw, err := r.ReadSlice('\n')
		if err != nil {
			return "", err
		}
		total += len(raw)
		if total > 32768 || len(lines) > 256 || len(raw) < 2 || raw[len(raw)-2] != '\r' {
			return "", errSIP
		}
		line := string(raw[:len(raw)-2])
		if line == "" {
			if len(lines) == 0 {
				return "\r\n", nil
			}
			break
		}
		if strings.ContainsAny(line, "\r\x00") {
			return "", errSIP
		}
		lines = append(lines, line)
		if len(lines) == 1 {
			continue
		}
		name, value, ok := strings.Cut(line, ":")
		if !ok || name == "" || name[0] == ' ' || name[0] == '\t' {
			return "", errSIP
		}
		value = strings.TrimSpace(value)
		switch strings.ToLower(strings.TrimSpace(name)) {
		case "content-length", "l":
			n, err := strconv.ParseUint(value, 10, 17)
			if err != nil || n > 65536 || index >= 0 {
				return "", errSIP
			}
			length, index = int(n), len(lines)-1
		case "content-type", "c":
			if kind != "" || value == "" {
				return "", errSIP
			}
			kind, _, _ = strings.Cut(strings.ToLower(value), ";")
			kind = strings.TrimSpace(kind)
		case "call-id", "i":
			if id != "" || value == "" || len(value) > 512 {
				return "", errSIP
			}
			id = value
		case "cseq":
			fields := strings.Fields(value)
			if len(fields) != 2 || method != "" {
				return "", errSIP
			}
			method = fields[1]
		}
	}
	start := strings.Fields(lines[0])
	if id == "" || index < 0 || method == "" || len(start) < 2 {
		return "", errSIP
	}
	response := start[0] == "SIP/2.0"
	status := 0
	if response {
		var err error
		status, err = strconv.Atoi(start[1])
		if err != nil || status < 100 || status > 699 {
			return "", errSIP
		}
	} else if len(start) != 3 || start[2] != "SIP/2.0" || method != start[0] {
		return "", errSIP
	}
	body := make([]byte, length)
	if _, err := io.ReadFull(r, body); err != nil {
		return "", err
	}
	payload := string(body)
	var port uint16
	end := !response && method == "BYE"
	rejected := method == "INVITE" && status >= 300
	if length > 0 {
		switch kind {
		case "application/sdp":
			var err error
			payload, port, err = rewriteSDP(payload, side, m.ip)
			if err != nil {
				return "", err
			}
			lines[index] = "Content-Length: " + strconv.Itoa(len(payload))
			if status >= 300 || (method != "INVITE" && method != "UPDATE" && method != "ACK" && method != "PRACK") {
				port = 0
			} else if port == 0 {
				end = true
			}
		case "application/dtmf-relay", "application/dtmf", "application/simple-message-summary", "message/sipfrag", "text/plain":
		default:
			return "", errSIP
		}
	}
	if err := m.update(id, side, port, end, rejected); err != nil {
		return "", err
	}
	return strings.Join(lines, "\r\n") + "\r\n\r\n" + payload, nil
}

func bridge(local, upstream net.Conn, stack *netstack.Net, ip netip.Addr) {
	m := &media{calls: make(map[string]*call), stack: stack, ip: ip}
	finished := make(chan error, 2)
	copyFrames := func(dst, src net.Conn, side int) {
		r := bufio.NewReaderSize(src, 8192)
		for {
			src.SetReadDeadline(time.Time{})
			if _, err := r.Peek(1); err != nil {
				finished <- err
				return
			}
			src.SetReadDeadline(time.Now().Add(15 * time.Second))
			msg, err := m.frame(r, side)
			if err != nil {
				finished <- err
				return
			}
			dst.SetWriteDeadline(time.Now().Add(15 * time.Second))
			if _, err = io.WriteString(dst, msg); err != nil {
				finished <- err
				return
			}
		}
	}
	go copyFrames(upstream, local, 0)
	go copyFrames(local, upstream, 1)
	ticker := time.NewTicker(30 * time.Second)
	defer ticker.Stop()
	for {
		select {
		case now := <-ticker.C:
			m.reap(now.Add(-5 * time.Minute).Unix())
		case err := <-finished:
			local.Close()
			upstream.Close()
			<-finished
			m.reap(1 << 62)
			switch err {
			case errSDP, errSIP, errMedia:
				fmt.Fprintln(os.Stderr, err)
			}
			return
		}
	}
}
