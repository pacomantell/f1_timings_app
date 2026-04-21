import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

/// Banner shown at the top of the table when track status is not green.
class TrackStatusBanner extends StatelessWidget {
  const TrackStatusBanner({super.key, required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final (label, color) = _statusInfo(status);
    if (label == null) return const SizedBox.shrink();

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(vertical: 6),
      color: color,
      child: Text(
        label,
        textAlign: TextAlign.center,
        style: const TextStyle(
          fontFamily: 'JetBrainsMono',
          fontSize: 13,
          fontWeight: FontWeight.bold,
          color: Colors.black,
        ),
      ),
    );
  }

  (String?, Color) _statusInfo(String status) => switch (status) {
        'yellow' => ('YELLOW FLAG', AppColors.scYellow),
        'sc' => ('SAFETY CAR', AppColors.scYellow),
        'vsc' => ('VIRTUAL SAFETY CAR', AppColors.scYellow),
        'red' => ('RED FLAG', AppColors.redFlag),
        'checkered' => ('CHEQUERED FLAG', Colors.white),
        _ => (null, Colors.transparent),
      };
}
