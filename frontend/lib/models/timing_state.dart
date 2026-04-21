import 'package:freezed_annotation/freezed_annotation.dart';

part 'timing_state.freezed.dart';
part 'timing_state.g.dart';

@freezed
class SectorTime with _$SectorTime {
  const factory SectorTime({
    double? value,
    @Default('none') String status,
  }) = _SectorTime;

  factory SectorTime.fromJson(Map<String, dynamic> json) => _$SectorTimeFromJson(json);
}

@freezed
class DriverRow with _$DriverRow {
  const factory DriverRow({
    required int driverNumber,
    required int position,
    required String nameAcronym,
    required String teamName,
    required String teamColour,
    String? headshotUrl,
    double? gapToLeader,
    double? interval,
    double? lastLap,
    double? bestLap,
    @Default(SectorTime()) SectorTime sector1,
    @Default(SectorTime()) SectorTime sector2,
    @Default(SectorTime()) SectorTime sector3,
    String? compound,
    int? tyreLaps,
    @Default(false) bool drsActive,
    @Default(false) bool inPit,
  }) = _DriverRow;

  factory DriverRow.fromJson(Map<String, dynamic> json) => _$DriverRowFromJson(json);
}

@freezed
class SessionInfo with _$SessionInfo {
  const factory SessionInfo({
    required int sessionKey,
    required String sessionName,
    required String circuitShortName,
    int? lapNumber,
    int? totalLaps,
    @Default('green') String trackStatus,
  }) = _SessionInfo;

  factory SessionInfo.fromJson(Map<String, dynamic> json) => _$SessionInfoFromJson(json);
}

@freezed
class TimingState with _$TimingState {
  const factory TimingState({
    required DateTime timestamp,
    required SessionInfo session,
    required List<DriverRow> drivers,
    @Default('timing_state') String msgType,
  }) = _TimingState;

  factory TimingState.fromJson(Map<String, dynamic> json) => _$TimingStateFromJson(json);
}
