import 'dart:async';
import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../../models/timing_state.dart';

const _wsUrl = String.fromEnvironment('WS_URL', defaultValue: 'ws://localhost:8000/ws/live');

final timingSocketProvider = StreamProvider<TimingState>((ref) {
  final channel = WebSocketChannel.connect(Uri.parse(_wsUrl));
  ref.onDispose(channel.sink.close);

  return channel.stream
      .cast<String>()
      .map((raw) => TimingState.fromJson(jsonDecode(raw) as Map<String, dynamic>));
});
