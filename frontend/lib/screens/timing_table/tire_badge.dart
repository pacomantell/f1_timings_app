import 'package:flutter/material.dart';
import '../../core/theme/tire_colors.dart';

/// One-letter compound abbreviation with Pirelli colour and tyre-life counter.
class TireBadge extends StatelessWidget {
  const TireBadge({
    super.key,
    required this.compound,
    required this.tyreLaps,
  });

  final String? compound;
  final int? tyreLaps;

  @override
  Widget build(BuildContext context) {
    final color = TireColors.fromCompound(compound);
    final label = _compoundLetter(compound);

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Circular compound badge
        Container(
          width: 22,
          height: 22,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(color: color, width: 2),
          ),
          alignment: Alignment.center,
          child: Text(
            label,
            style: TextStyle(
              fontFamily: 'JetBrainsMono',
              fontSize: 11,
              fontWeight: FontWeight.bold,
              color: color,
            ),
          ),
        ),
        const SizedBox(width: 4),
        // Tyre age
        Text(
          tyreLaps != null ? '$tyreLaps' : '--',
          style: const TextStyle(
            fontFamily: 'JetBrainsMono',
            fontSize: 11,
            color: Color(0xFF9999AA),
          ),
        ),
      ],
    );
  }

  String _compoundLetter(String? compound) {
    return switch (compound?.toUpperCase()) {
      'SOFT' => 'S',
      'MEDIUM' => 'M',
      'HARD' => 'H',
      'INTERMEDIATE' => 'I',
      'WET' => 'W',
      _ => '?',
    };
  }
}
