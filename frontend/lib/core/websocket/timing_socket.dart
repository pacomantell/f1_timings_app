import 'dart:async';
import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../../models/timing_state.dart';

const _wsUrl = String.fromEnvironment(
  'WS_URL',
  defaultValue: 'ws://localhost:8000/ws/live',
);

/// StreamProvider<TimingState> that:
/// - Connects to the backend WebSocket.
/// - Parses the envelope {"msg_type": ..., "payload": {...}}.
/// - Filters out heartbeat messages (only emits on timing_state).
/// - Reconnects automatically with exponential back-off on error/disconnect.
final timingSocketProvider = StreamProvider<TimingState>((ref) {
  final controller = StreamController<TimingState>();

  WebSocketChannel? channel;
  StreamSubscription<dynamic>? sub;
  Timer? reconnectTimer;
  bool disposed = false;
  int retryDelay = 1; // seconds

  void connect() {
    if (disposed) return;

    try {
      channel = WebSocketChannel.connect(Uri.parse(_wsUrl));
    } catch (_) {
      _scheduleReconnect();
      return;
    }

    sub = channel!.stream.listen(
      (raw) {
        if (disposed) return;
        try {
          final map = jsonDecode(raw as String) as Map<String, dynamic>;
          final msgType = map['msg_type'] as String?;
          if (msgType == 'timing_state') {
            final state = TimingState.fromEnvelope(map);
            controller.add(state);
            retryDelay = 1; // reset back-off on successful message
          }
          // heartbeat messages are silently ignored
        } catch (_) {
          // malformed JSON — ignore individual message
        }
      },
      onError: (_) => _scheduleReconnect(),
      onDone: _scheduleReconnect,
      cancelOnError: false,
    );
  }

  void _scheduleReconnect() {
    if (disposed) return;
    sub?.cancel();
    channel?.sink.close();
    reconnectTimer?.cancel();
    reconnectTimer = Timer(Duration(seconds: retryDelay), () {
      if (!disposed) {
        retryDelay = (retryDelay * 2).clamp(1, 30);
        connect();
      }
    });
  }

  connect();

  ref.onDispose(() {
    disposed = true;
    reconnectTimer?.cancel();
    sub?.cancel();
    channel?.sink.close();
    controller.close();
  });

  return controller.stream;
});
