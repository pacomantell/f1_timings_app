import 'package:flutter/material.dart';

class AppColors {
  static const bgPrimary    = Color(0xFF15151E);
  static const bgSecondary  = Color(0xFF1E1E2E);
  static const textPrimary  = Color(0xFFFFFFFF);
  static const textSecondary = Color(0xFF9999AA);
  static const rowDivider   = Color(0xFF2A2A3E);

  static const sectorPurple = Color(0xFFAA00FF);
  static const sectorGreen  = Color(0xFF00D2BE);
  static const sectorYellow = Color(0xFFFFF200);

  static const scYellow  = Color(0xFFFFC906);
  static const redFlag   = Color(0xFFE8002D);
  static const flagGreen = Color(0xFF00D2BE);

  // Teams 2025
  static const redBull     = Color(0xFF3671C6);
  static const ferrari     = Color(0xFFE8002D);
  static const mercedes    = Color(0xFF27F4D2);
  static const mclaren     = Color(0xFFFF8000);
  static const astonMartin = Color(0xFF229971);
  static const alpine      = Color(0xFFFF87BC);
  static const williams    = Color(0xFF64C4FF);
  static const vcarb       = Color(0xFF6692FF);
  static const haas        = Color(0xFFB6BABD);
  static const kickSauber  = Color(0xFF52E252);
}

class AppTextStyles {
  static const lapTime = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 13,
    color: AppColors.textPrimary,
  );
  static const driverAcronym = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 14,
    fontWeight: FontWeight.bold,
    color: AppColors.textPrimary,
  );
  static const position = TextStyle(
    fontFamily: 'JetBrainsMono',
    fontSize: 16,
    fontWeight: FontWeight.bold,
    color: AppColors.textPrimary,
  );
  static const columnHeader = TextStyle(
    fontSize: 11,
    fontWeight: FontWeight.w600,
    color: AppColors.textSecondary,
    letterSpacing: 0.5,
  );
}

class AppTheme {
  static ThemeData get dark => ThemeData(
    brightness: Brightness.dark,
    scaffoldBackgroundColor: AppColors.bgPrimary,
    colorScheme: const ColorScheme.dark(
      surface: AppColors.bgPrimary,
      primary: AppColors.sectorGreen,
    ),
    fontFamily: 'JetBrainsMono',
  );
}
