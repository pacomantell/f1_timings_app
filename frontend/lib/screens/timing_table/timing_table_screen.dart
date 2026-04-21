import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../core/theme/app_theme.dart';
import '../../providers/timing_state_provider.dart';
import 'timing_table.dart';

class TimingTableScreen extends ConsumerWidget {
  const TimingTableScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final asyncState = ref.watch(timingStateProvider);

    return Scaffold(
      backgroundColor: AppColors.bgPrimary,
      appBar: asyncState.when(
        data: (state) => AppBar(
          backgroundColor: AppColors.bgSecondary,
          titleSpacing: 16,
          title: Row(
            children: [
              Text(
                state.session.circuitShortName,
                style: const TextStyle(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: AppColors.textPrimary,
                ),
              ),
              const SizedBox(width: 12),
              _StatusDot(status: state.session.trackStatus),
              const SizedBox(width: 8),
              Text(
                state.session.sessionName,
                style: const TextStyle(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 14,
                  color: AppColors.textSecondary,
                ),
              ),
            ],
          ),
          actions: [
            if (state.session.lapNumber != null)
              Padding(
                padding: const EdgeInsets.only(right: 16),
                child: Center(
                  child: Text(
                    'LAP ${state.session.lapNumber}'
                    '${state.session.totalLaps != null ? '/${state.session.totalLaps}' : ''}',
                    style: const TextStyle(
                      fontFamily: 'JetBrainsMono',
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                      color: AppColors.textPrimary,
                    ),
                  ),
                ),
              ),
          ],
        ),
        loading: () => AppBar(
          backgroundColor: AppColors.bgSecondary,
          title: const Text(
            'F1 Live Timing',
            style: TextStyle(
              fontFamily: 'JetBrainsMono',
              color: AppColors.textPrimary,
            ),
          ),
        ),
        error: (_, __) => AppBar(
          backgroundColor: AppColors.bgSecondary,
          title: const Text(
            'F1 Live Timing',
            style: TextStyle(
              fontFamily: 'JetBrainsMono',
              color: AppColors.textPrimary,
            ),
          ),
        ),
      ),
      body: asyncState.when(
        data: (state) => TimingTable(state: state),
        loading: () => const Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              CircularProgressIndicator(
                color: AppColors.sectorGreen,
                strokeWidth: 2,
              ),
              SizedBox(height: 16),
              Text(
                'Connecting to timing server...',
                style: TextStyle(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 13,
                  color: AppColors.textSecondary,
                ),
              ),
            ],
          ),
        ),
        error: (e, _) => Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.wifi_off, color: AppColors.textSecondary, size: 48),
              const SizedBox(height: 16),
              const Text(
                'Waiting for session data...',
                style: TextStyle(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 13,
                  color: AppColors.textSecondary,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Reconnecting automatically',
                style: TextStyle(
                  fontFamily: 'JetBrainsMono',
                  fontSize: 11,
                  color: AppColors.textSecondary.withAlpha(153),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Small coloured dot indicating track status.
class _StatusDot extends StatelessWidget {
  const _StatusDot({required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final color = switch (status) {
      'green' => AppColors.flagGreen,
      'yellow' => AppColors.scYellow,
      'sc' => AppColors.scYellow,
      'vsc' => AppColors.scYellow,
      'red' => AppColors.redFlag,
      _ => AppColors.textSecondary,
    };
    return Container(
      width: 8,
      height: 8,
      decoration: BoxDecoration(color: color, shape: BoxShape.circle),
    );
  }
}
