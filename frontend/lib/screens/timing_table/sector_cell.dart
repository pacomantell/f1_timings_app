import 'package:flutter/material.dart';
import '../../models/timing_state.dart';
import '../../core/theme/app_theme.dart';

/// Formats a sector time in seconds to "24.123".
String formatSector(double? seconds) {
  if (seconds == null) return '--.---';
  return seconds.toStringAsFixed(3);
}

/// Returns the display colour for a sector status token.
Color sectorColor(String status) => switch (status) {
      'purple' => AppColors.sectorPurple,
      'green' => AppColors.sectorGreen,
      'yellow' => AppColors.sectorYellow,
      'white' => Colors.white,
      _ => Colors.grey.shade700,
    };

/// A single sector time cell showing value and status colour.
class SectorCell extends StatelessWidget {
  const SectorCell({super.key, required this.sector});

  final SectorTime sector;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 60,
      child: Text(
        formatSector(sector.value),
        style: TextStyle(
          fontFamily: 'JetBrainsMono',
          fontSize: 12,
          color: sectorColor(sector.status),
          fontWeight: sector.status == 'purple'
              ? FontWeight.bold
              : FontWeight.normal,
        ),
        textAlign: TextAlign.center,
      ),
    );
  }
}
