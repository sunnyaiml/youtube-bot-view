"""
WebRTC Spoofer — Prevent IP leaks and control STUN/TURN behavior.

WebRTC can leak the real IP address even behind a proxy by making
STUN requests. This spoofer blocks those leaks while keeping
WebRTC functional enough that fingerprint checks don't flag its absence.
"""

from ...utils.logger import get_logger

logger = get_logger('spoofers.webrtc')


class WebRTCSpoofer:
    """Controls WebRTC behavior to prevent IP leaks."""

    @classmethod
    def generate_script(cls, proxy_ip: str = None) -> str:
        """
        Generate WebRTC control script.
        
        Args:
            proxy_ip: If set, override ICE candidates to show this IP.
                      If None, block real IP leaks but keep WebRTC present.
        """
        if proxy_ip:
            return cls._generate_ip_override_script(proxy_ip)
        else:
            return cls._generate_leak_prevention_script()

    @classmethod
    def _generate_leak_prevention_script(cls) -> str:
        """Block real IP leaks while keeping WebRTC APIs present."""
        return """
        (function() {
            // Override RTCPeerConnection to prevent IP leaks
            const _OrigRTC = window.RTCPeerConnection || window.webkitRTCPeerConnection;
            if (!_OrigRTC) return;

            const handler = {
                construct: function(target, args) {
                    const config = args[0] || {};
                    
                    // Force relay-only mode (no STUN = no leak)
                    config.iceTransportPolicy = 'relay';
                    
                    // Remove public STUN servers
                    if (config.iceServers) {
                        config.iceServers = config.iceServers.filter(s => {
                            const urls = Array.isArray(s.urls) ? s.urls : [s.urls || s.url];
                            return !urls.some(u => u && u.includes('stun:'));
                        });
                    }
                    
                    return new target(config);
                }
            };

            window.RTCPeerConnection = new Proxy(_OrigRTC, handler);
            
            // Preserve toString
            Object.defineProperty(window.RTCPeerConnection, 'toString', {
                value: function() { return 'function RTCPeerConnection() { [native code] }'; }
            });
            
            // Keep webkitRTCPeerConnection as an alias
            if (window.webkitRTCPeerConnection) {
                window.webkitRTCPeerConnection = window.RTCPeerConnection;
            }
        })();
        """

    @classmethod
    def _generate_ip_override_script(cls, proxy_ip: str) -> str:
        """Override ICE candidates to report the proxy IP instead of real IP."""
        return f"""
        (function() {{
            const _OrigRTC = window.RTCPeerConnection || window.webkitRTCPeerConnection;
            if (!_OrigRTC) return;

            const FAKE_IP = '{proxy_ip}';
            
            const handler = {{
                construct: function(target, args) {{
                    const peerConnection = new target(...args);
                    
                    // Intercept ICE candidate events
                    const origAddEventListener = peerConnection.addEventListener.bind(peerConnection);
                    peerConnection.addEventListener = function(type, listener, options) {{
                        if (type === 'icecandidate') {{
                            const wrappedListener = function(event) {{
                                if (event.candidate && event.candidate.candidate) {{
                                    // Replace IP in candidate string
                                    const modified = new RTCIceCandidate({{
                                        ...event.candidate,
                                        candidate: event.candidate.candidate.replace(
                                            /([0-9]{{1,3}}\\.?){{4}}/g, FAKE_IP
                                        )
                                    }});
                                    listener({{ ...event, candidate: modified }});
                                    return;
                                }}
                                listener(event);
                            }};
                            return origAddEventListener(type, wrappedListener, options);
                        }}
                        return origAddEventListener(type, listener, options);
                    }};
                    
                    return peerConnection;
                }}
            }};

            window.RTCPeerConnection = new Proxy(_OrigRTC, handler);
            Object.defineProperty(window.RTCPeerConnection, 'toString', {{
                value: function() {{ return 'function RTCPeerConnection() {{ [native code] }}'; }}
            }});
            
            if (window.webkitRTCPeerConnection) {{
                window.webkitRTCPeerConnection = window.RTCPeerConnection;
            }}
        }})();
        """
