import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../core/websocket/timing_socket.dart';
import '../models/timing_state.dart';

/// Re-export of the WebSocket stream, typed as StreamProvider<TimingState>.
final timingStateProvider = timingSocketProvider;

/// Per-driver provider — rebuilds only the row for [driverNumber].
/// Derived from timingStateProvider so the tree does not re-evaluate all
/// 20 rows when a single driver's data changes.
final driverRowProvider = Provider.family<DriverRow?, int>((ref, driverNumber) {
  return ref.watch(timingStateProvider).maybeWhen(
        data: (state) => state.drivers
            .where((d) => d.driverNumber == driverNumber)
            .firstOrNull,
        orElse: () => null,
      );
});
