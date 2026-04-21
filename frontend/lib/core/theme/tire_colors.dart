import 'package:flutter/material.dart';

class TireColors {
  static const soft         = Color(0xFFE8002D);
  static const medium       = Color(0xFFFFF200);
  static const hard         = Color(0xFFFFFFFF);
  static const intermediate = Color(0xFF43B02A);
  static const wet          = Color(0xFF0067FF);

  static Color fromCompound(String? compound) => switch (compound?.toUpperCase()) {
    'SOFT'         => soft,
    'MEDIUM'       => medium,
    'HARD'         => hard,
    'INTERMEDIATE' => intermediate,
    'WET'          => wet,
    _              => Colors.grey.shade600,
  };
}
