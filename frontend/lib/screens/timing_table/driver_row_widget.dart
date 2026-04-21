import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../models/timing_state.dart';
import '../../providers/timing_state_provider.dart';
import '../../core/theme/app_theme.dart';
import 'sector_cell.dart';
import 'tire_badge.dart';
import 'drs_indicator.dart';

/// Formats seconds (double) to "1:15.423" lap time display.
String formatLapTime(double? seconds) {
  if (seconds == null) return '--:--.---';
  final min = (seconds ~/ 60);
  final sec = seconds % 60;
  return '$min:${sec.toStringAsFixed(3).padLeft(6, '0')}';
}

/// Formats gap/interval in seconds to "+1.234" or "Leader".
String formatGap(double? value, bool isLeader) {
  if (isLeader) return 'Leader';
  if (value == null) return '--';
  return '+${value.toStringAsFixed(3)}';
}

/// Parses a "#RRGGBB" or "RRGGBB" hex string to a Color.
/// Logs a debug message (no-op in release builds) when parsing fails.
Color hexToColor(String hex) {
  final clean = hex.replaceFirst('#', '');
  if (clean.length == 6) {
    try {
      return Color(int.parse('FF$clean', radix: 16));
    } catch (_) {
      debugPrint('hexToColor: invalid hex value "$hex"');
    }
  }
  return Colors.grey;
}

/// A single driver row in the timing table.
/// Wrapped as a Consumer scoped to one [driverNumber] so only this row
/// rebuilds when that driver's data changes.
class DriverRowWidget extends ConsumerWidget {
  const DriverRowWidget({
    super.key,
    required this.driverNumber,
    required this.isEven,
  });

  final int driverNumber;
  final bool isEven;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final driver = ref.watch(driverRowProvider(driverNumber));

    if (driver == null) {
      return const SizedBox(height: 36);
    }

    return _DriverRowContent(driver: driver, isEven: isEven);
  }
}

class _DriverRowContent extends StatelessWidget {
  const _DriverRowContent({required this.driver, required this.isEven});

  final DriverRow driver;
  final bool isEven;

  @override
  Widget build(BuildContext context) {
    final teamColor = hexToColor(driver.teamColour);
    final dimmed = driver.inPit;
    final opacity = dimmed ? 0.55 : 1.0;
    final rowBg = isEven
        ? AppColors.bgSecondary
        : AppColors.bgPrimary;

    return Opacity(
      opacity: opacity,
      child: Container(
        height: 36,
        color: rowBg,
        child: Row(
          children: [
            // Team colour left accent
            Container(width: 3, height: 36, color: teamColor),

            // POS + DRS badge
            SizedBox(
              width: 48,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    '${driver.position}',
                    style: AppTextStyles.position,
                    textAlign: TextAlign.center,
                  ),
                  if (driver.drsActive) ...[
                    const SizedBox(width: 2),
                    DrsIndicator(active: true),
                  ],
                ],
              ),
            ),

            // DRIVER (acronym + number)
            SizedBox(
              width: 70,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      driver.nameAcronym,
                      style: AppTextStyles.driverAcronym,
                      overflow: TextOverflow.ellipsis,
                    ),
                    Text(
                      '#${driver.driverNumber}',
                      style: const TextStyle(
                        fontFamily: 'JetBrainsMono',
                        fontSize: 9,
                        color: AppColors.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
            ),

            // INTERVAL / PIT badge
            SizedBox(
              width: 80,
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 4),
                child: driver.inPit
                    ? Container(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 6, vertical: 1),
                        decoration: BoxDecoration(
                          color: Colors.grey.shade700,
                          borderRadius: BorderRadius.circular(3),
                        ),
                        child: const Text(
                          'PIT',
                          style: TextStyle(
                            fontFamily: 'JetBrainsMono',
                            fontSize: 11,
                            fontWeight: FontWeight.bold,
                            color: Colors.white,
                          ),
                        ),
                      )
                    : Text(
                        formatGap(driver.interval, driver.position == 1),
                        style: const TextStyle(
                          fontFamily: 'JetBrainsMono',
                          fontSize: 12,
                          color: AppColors.textSecondary,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
              ),
            ),

            // LAST LAP
            SizedBox(
              width: 80,
              child: Text(
                formatLapTime(driver.lastLap),
                style: AppTextStyles.lapTime,
                textAlign: TextAlign.center,
              ),
            ),

            // S1
            SectorCell(sector: driver.sector1),

            // S2
            SectorCell(sector: driver.sector2),

            // S3
            SectorCell(sector: driver.sector3),

            // TYRE
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 6),
                child: TireBadge(
                  compound: driver.compound,
                  tyreLaps: driver.tyreLaps,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
