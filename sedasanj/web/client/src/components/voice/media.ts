import { Web, type Session } from 'sip.js';

export const mediaError = 'SS-VOICE-0008';
export const relayError = 'SS-VOICE-0009';
export const relayHint = 'مرورگر به رلهٔ صدا وصل نشد. دسترسی شبکه به TURN را بررسی کنید و دوباره تماس بگیرید. ' + relayError;
export const mediaHint = 'مجوز میکروفون و اتصال شبکه را بررسی کنید و دوباره تماس بگیرید. ' + mediaError;

// The server issues ten-minute TURN credentials. Keep a safety margin for setup
// and use elapsed time locally so clock skew does not invalidate fresh grants.
export function iceLease(fetchServers: (signal: AbortSignal) => Promise<RTCIceServer[]>) {
  const requestTimeout = 5000;
  let cache: RTCIceServer[] | undefined;
  let issued = 0;
  let started = 0;
  let pending: Promise<RTCIceServer[]> | undefined;
  let controller: AbortController | undefined;
  function reset() {
    controller?.abort();
    pending = undefined;
    controller = undefined;
    cache = undefined;
  }
  function refresh() {
    const start = Date.now();
    // A frozen tab may resume before its timeout callback runs. Do not let a
    // suspended preload block the next call or replace a newer credential.
    if (pending) {
      if (start >= started && start - started < requestTimeout) return pending;
      controller?.abort();
    }
    const job = new AbortController();
    controller = job;
    started = start;
    const timeout = setTimeout(() => job.abort(), requestTimeout);
    const aborted = new Promise<never>((_, reject) => {
      job.signal.addEventListener('abort', () => reject(new Error(mediaError)), { once: true });
    });
    pending = Promise.race([fetchServers(job.signal), aborted]).then(servers => {
      const age = Date.now() - start;
      if (job.signal.aborted || age < 0 || age >= requestTimeout || !servers.length) throw new Error(mediaError);
      issued = start;
      cache = servers;
      return servers;
    }).catch(error => {
      if (controller === job && [401, 403].includes(error?.status)) cache = undefined;
      throw error;
    }).finally(() => {
      clearTimeout(timeout);
      if (controller === job) {
        pending = undefined;
        controller = undefined;
      }
    });
    return pending;
  }
  function get() {
    const age = Date.now() - issued;
    if (!cache || age < 0 || age >= 480000) return refresh();
    if (age >= 300000) void refresh().catch(() => undefined);
    return Promise.resolve(cache);
  }
  return { get, reset, warm: () => { void get().catch(() => undefined); } };
}

export function createMedia(call: Session, servers: RTCIceServer[], relayOnly: boolean,
  current: () => boolean, fail: (hint: string) => void) {
  const factory = Web.defaultSessionDescriptionHandlerFactory(async constraints => {
    if (!current()) throw new Error(mediaError);
    const stream = await navigator.mediaDevices.getUserMedia(constraints);
    if (!current() || !handler.peerConnection) {
      stream.getTracks().forEach(track => track.stop());
      throw new Error(mediaError);
    }
    stream.getAudioTracks().forEach(track => track.addEventListener('ended', () => {
      if (current() && handler.peerConnection) fail(mediaHint);
    }, { once: true }));
    return stream;
  });
  const handler = factory(call, {
    iceGatheringTimeout: 6500,
    peerConnectionConfiguration: { iceServers: servers, iceTransportPolicy: relayOnly ? 'relay' : 'all' },
  });
  const pc = handler.peerConnection!;
  let deadline: ReturnType<typeof setTimeout> | undefined;
  let gathered: ReturnType<typeof setTimeout> | undefined;
  const check = () => {
    clearTimeout(deadline);
    if (!current() || !handler.peerConnection) return;
    if (pc.iceConnectionState === 'failed' || pc.connectionState === 'failed') fail(mediaHint);
    else if (pc.iceConnectionState === 'disconnected' || pc.connectionState === 'disconnected') {
      deadline = setTimeout(() => { if (current() && handler.peerConnection) fail(mediaHint); }, 10000);
    }
  };
  pc.addEventListener('iceconnectionstatechange', check);
  pc.addEventListener('connectionstatechange', check);
  // Only the real call allocates TURN. Keep TCP/TLS and LAN alternatives
  // available without waiting for every unreachable address after a relay.
  const candidate = (event: RTCPeerConnectionIceEvent) => {
    if (event.candidate?.type !== 'relay' || gathered) return;
    gathered = setTimeout(() => {
      if (current() && handler.peerConnection) handler.iceGatheringComplete();
    }, 350);
  };
  pc.addEventListener('icecandidate', candidate);
  const describe = handler.getDescription.bind(handler);
  handler.getDescription = async (...args) => {
    const result = await describe(...args);
    if (relayOnly && !/^a=candidate:.* typ relay\b/m.test(result.body)) {
      if (current()) fail(relayHint);
      throw new Error(relayError);
    }
    return result;
  };
  const close = handler.close.bind(handler);
  handler.close = () => {
    clearTimeout(deadline);
    clearTimeout(gathered);
    pc.removeEventListener('icecandidate', candidate);
    pc.removeEventListener('iceconnectionstatechange', check);
    pc.removeEventListener('connectionstatechange', check);
    close();
  };
  return handler;
}

export async function audioPackets(pc: RTCPeerConnection) {
  const stats = await pc.getStats();
  let sent = 0, received = 0;
  stats.forEach(row => {
    if ((row.kind ?? row.mediaType) !== 'audio') return;
    if (row.type === 'inbound-rtp') received += row.packetsReceived || 0;
    if (row.type === 'outbound-rtp') sent += row.packetsSent || 0;
  });
  return { sent, received };
}
