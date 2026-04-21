// Dart mirror of backend/models/timing_state.py
// Hand-written (no code generation) — plain immutable classes with fromJson factories.
// JSON keys are snake_case (backend Pydantic) → camelCase Dart fields.

class SectorTime {
  final double? value;
  final String status; // "purple" | "green" | "yellow" | "white" | "none"

  const SectorTime({this.value, this.status = 'none'});

  factory SectorTime.fromJson(Map<String, dynamic> json) {
    return SectorTime(
      value: (json['value'] as num?)?.toDouble(),
      status: (json['status'] as String?) ?? 'none',
    );
  }

  SectorTime copyWith({double? value, String? status}) {
    return SectorTime(
      value: value ?? this.value,
      status: status ?? this.status,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is SectorTime &&
          value == other.value &&
          status == other.status;

  @override
  int get hashCode => Object.hash(value, status);

  @override
  String toString() => 'SectorTime(value: $value, status: $status)';
}

class DriverRow {
  final int driverNumber;
  final int position;
  final String nameAcronym;
  final String teamName;
  final String teamColour; // hex without '#', e.g. "3671C6"
  final String? headshotUrl;
  final double? gapToLeader;
  final double? interval;
  final double? lastLap;
  final double? bestLap;
  final SectorTime sector1;
  final SectorTime sector2;
  final SectorTime sector3;
  final String? compound; // "SOFT" | "MEDIUM" | "HARD" | "INTERMEDIATE" | "WET"
  final int? tyreLaps;
  final bool drsActive;
  final bool inPit;

  const DriverRow({
    required this.driverNumber,
    required this.position,
    required this.nameAcronym,
    required this.teamName,
    required this.teamColour,
    this.headshotUrl,
    this.gapToLeader,
    this.interval,
    this.lastLap,
    this.bestLap,
    this.sector1 = const SectorTime(),
    this.sector2 = const SectorTime(),
    this.sector3 = const SectorTime(),
    this.compound,
    this.tyreLaps,
    this.drsActive = false,
    this.inPit = false,
  });

  factory DriverRow.fromJson(Map<String, dynamic> json) {
    SectorTime parseSector(dynamic raw) {
      if (raw == null) return const SectorTime();
      return SectorTime.fromJson(raw as Map<String, dynamic>);
    }

    return DriverRow(
      driverNumber: (json['driver_number'] as int?) ?? 0,
      position: (json['position'] as int?) ?? 0,
      nameAcronym: (json['name_acronym'] as String?) ?? '???',
      teamName: (json['team_name'] as String?) ?? '',
      teamColour: (json['team_colour'] as String?) ?? '888888',
      headshotUrl: json['headshot_url'] as String?,
      gapToLeader: (json['gap_to_leader'] as num?)?.toDouble(),
      interval: (json['interval'] as num?)?.toDouble(),
      lastLap: (json['last_lap'] as num?)?.toDouble(),
      bestLap: (json['best_lap'] as num?)?.toDouble(),
      sector1: parseSector(json['sector_1']),
      sector2: parseSector(json['sector_2']),
      sector3: parseSector(json['sector_3']),
      compound: json['compound'] as String?,
      tyreLaps: json['tyre_laps'] as int?,
      drsActive: (json['drs_active'] as bool?) ?? false,
      inPit: (json['in_pit'] as bool?) ?? false,
    );
  }

  DriverRow copyWith({
    int? driverNumber,
    int? position,
    String? nameAcronym,
    String? teamName,
    String? teamColour,
    String? headshotUrl,
    double? gapToLeader,
    double? interval,
    double? lastLap,
    double? bestLap,
    SectorTime? sector1,
    SectorTime? sector2,
    SectorTime? sector3,
    String? compound,
    int? tyreLaps,
    bool? drsActive,
    bool? inPit,
  }) {
    return DriverRow(
      driverNumber: driverNumber ?? this.driverNumber,
      position: position ?? this.position,
      nameAcronym: nameAcronym ?? this.nameAcronym,
      teamName: teamName ?? this.teamName,
      teamColour: teamColour ?? this.teamColour,
      headshotUrl: headshotUrl ?? this.headshotUrl,
      gapToLeader: gapToLeader ?? this.gapToLeader,
      interval: interval ?? this.interval,
      lastLap: lastLap ?? this.lastLap,
      bestLap: bestLap ?? this.bestLap,
      sector1: sector1 ?? this.sector1,
      sector2: sector2 ?? this.sector2,
      sector3: sector3 ?? this.sector3,
      compound: compound ?? this.compound,
      tyreLaps: tyreLaps ?? this.tyreLaps,
      drsActive: drsActive ?? this.drsActive,
      inPit: inPit ?? this.inPit,
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is DriverRow &&
          driverNumber == other.driverNumber &&
          position == other.position &&
          nameAcronym == other.nameAcronym &&
          teamName == other.teamName &&
          teamColour == other.teamColour &&
          headshotUrl == other.headshotUrl &&
          gapToLeader == other.gapToLeader &&
          interval == other.interval &&
          lastLap == other.lastLap &&
          bestLap == other.bestLap &&
          sector1 == other.sector1 &&
          sector2 == other.sector2 &&
          sector3 == other.sector3 &&
          compound == other.compound &&
          tyreLaps == other.tyreLaps &&
          drsActive == other.drsActive &&
          inPit == other.inPit;

  @override
  int get hashCode => Object.hashAll([
        driverNumber, position, nameAcronym, teamName, teamColour,
        headshotUrl, gapToLeader, interval, lastLap, bestLap,
        sector1, sector2, sector3, compound, tyreLaps, drsActive, inPit,
      ]);

  @override
  String toString() => 'DriverRow(#$driverNumber $nameAcronym P$position)';
}

class SessionInfo {
  final int sessionKey;
  final String sessionName;
  final String circuitShortName;
  final int? lapNumber;
  final int? totalLaps;
  final String trackStatus; // "green" | "yellow" | "sc" | "vsc" | "red" | "checkered"

  const SessionInfo({
    required this.sessionKey,
    required this.sessionName,
    required this.circuitShortName,
    this.lapNumber,
    this.totalLaps,
    this.trackStatus = 'green',
  });

  factory SessionInfo.fromJson(Map<String, dynamic> json) {
    return SessionInfo(
      sessionKey: json['session_key'] as int,
      sessionName: json['session_name'] as String,
      circuitShortName: json['circuit_short_name'] as String,
      lapNumber: json['lap_number'] as int?,
      totalLaps: json['total_laps'] as int?,
      trackStatus: (json['track_status'] as String?) ?? 'green',
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is SessionInfo &&
          sessionKey == other.sessionKey &&
          sessionName == other.sessionName &&
          circuitShortName == other.circuitShortName &&
          lapNumber == other.lapNumber &&
          totalLaps == other.totalLaps &&
          trackStatus == other.trackStatus;

  @override
  int get hashCode => Object.hashAll([
        sessionKey, sessionName, circuitShortName,
        lapNumber, totalLaps, trackStatus,
      ]);

  @override
  String toString() =>
      'SessionInfo($sessionName @ $circuitShortName, lap $lapNumber/$totalLaps)';
}

class TimingState {
  final DateTime timestamp;
  final SessionInfo session;
  final List<DriverRow> drivers;
  final String msgType;

  const TimingState({
    required this.timestamp,
    required this.session,
    required this.drivers,
    this.msgType = 'timing_state',
  });

  /// Parses the raw WebSocket envelope:
  /// {"msg_type": "timing_state", "payload": { ...TimingState fields... }}
  factory TimingState.fromEnvelope(Map<String, dynamic> envelope) {
    final payload = envelope['payload'] as Map<String, dynamic>;
    return TimingState.fromJson(payload);
  }

  factory TimingState.fromJson(Map<String, dynamic> json) {
    return TimingState(
      timestamp: DateTime.parse(json['timestamp'] as String),
      session: SessionInfo.fromJson(json['session'] as Map<String, dynamic>),
      drivers: (json['drivers'] as List<dynamic>)
          .map((d) => DriverRow.fromJson(d as Map<String, dynamic>))
          .toList(),
      msgType: (json['msg_type'] as String?) ?? 'timing_state',
    );
  }

  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      other is TimingState &&
          timestamp == other.timestamp &&
          session == other.session &&
          msgType == other.msgType &&
          _driversEqual(other.drivers);

  bool _driversEqual(List<DriverRow> other) {
    if (drivers.length != other.length) return false;
    for (var i = 0; i < drivers.length; i++) {
      if (drivers[i] != other[i]) return false;
    }
    return true;
  }

  @override
  int get hashCode => Object.hashAll([timestamp, session, msgType, ...drivers]);

  @override
  String toString() =>
      'TimingState(${session.sessionName}, ${drivers.length} drivers)';
}
