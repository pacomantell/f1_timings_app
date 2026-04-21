import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../core/theme/app_theme.dart';
import '../../providers/timing_state_provider.dart';

class TimingTableScreen extends ConsumerWidget {
  const TimingTableScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final asyncState = ref.watch(timingStateProvider);

    return Scaffold(
      backgroundColor: AppColors.bgPrimary,
      appBar: AppBar(
        backgroundColor: AppColors.bgSecondary,
        title: const Text('F1 Live Timing', style: TextStyle(color: AppColors.textPrimary)),
      ),
      body: asyncState.when(
        data: (state) => Center(
          child: Text(
            '${state.drivers.length} drivers — ${state.session.sessionName}',
            style: AppTextStyles.lapTime.copyWith(color: AppColors.sectorGreen),
          ),
        ),
        loading: () => const Center(child: CircularProgressIndicator(color: AppColors.sectorGreen)),
        error: (e, _) => Center(
          child: Text('Connecting to timing server…', style: AppTextStyles.lapTime.copyWith(color: AppColors.textSecondary)),
        ),
      ),
    );
  }
}
