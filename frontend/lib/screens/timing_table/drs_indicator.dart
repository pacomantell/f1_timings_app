import 'package:flutter/material.dart';

/// Small "DRS" badge shown when DRS is active.
class DrsIndicator extends StatelessWidget {
  const DrsIndicator({super.key, required this.active});

  final bool active;

  @override
  Widget build(BuildContext context) {
    if (!active) return const SizedBox.shrink();
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
      decoration: BoxDecoration(
        color: const Color(0xFF00D2BE),
        borderRadius: BorderRadius.circular(3),
      ),
      child: const Text(
        'DRS',
        style: TextStyle(
          fontFamily: 'JetBrainsMono',
          fontSize: 9,
          fontWeight: FontWeight.bold,
          color: Colors.black,
        ),
      ),
    );
  }
}
