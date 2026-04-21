import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../core/websocket/timing_socket.dart';
import '../models/timing_state.dart';

// Re-exports the WebSocket stream for use in screens
final timingStateProvider = timingSocketProvider;

// Per-driver provider — rebuilds only the affected row
final driverRowProvider = Provider.family<DriverRow?, int>((ref, driverNumber) {
  return ref.watch(timingStateProvider).maybeWhen(
    data: (state) => state.drivers
        .where((d) => d.driverNumber == driverNumber)
        .firstOrNull,
    orElse: () => null,
  );
});
