import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';
import '../../models/timing_state.dart';
import 'driver_row_widget.dart';
import 'track_status_banner.dart';

/// Column header row configuration.
/// Widths must match driver row layout: 3px bar + 48px pos = 51 combined,
/// but header row starts with a spacer for the colour bar (3px) then POS (48px).
const _headers = [
  _ColHeader('', 3),    // team colour bar spacer
  _ColHeader('POS', 48),
  _ColHeader('DRIVER', 70),
  _ColHeader('INTERVAL', 80),
  _ColHeader('LAST LAP', 80),
  _ColHeader('S1', 60),
  _ColHeader('S2', 60),
  _ColHeader('S3', 60),
  _ColHeader('TYRE', 0), // Expanded
];

class _ColHeader {
  final String label;
  final double width; // 0 = Expanded

  const _ColHeader(this.label, this.width);
}

/// Full timing table: header row + one DriverRowWidget per driver.
class TimingTable extends StatelessWidget {
  const TimingTable({super.key, required this.state});

  final TimingState state;

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        TrackStatusBanner(status: state.session.trackStatus),
        const _HeaderRow(),
        Expanded(
          child: ListView.builder(
            itemCount: state.drivers.length,
            itemExtent: 36,
            itemBuilder: (context, index) {
              final driver = state.drivers[index];
              return DriverRowWidget(
                key: ValueKey(driver.driverNumber),
                driverNumber: driver.driverNumber,
                isEven: index.isEven,
              );
            },
          ),
        ),
      ],
    );
  }
}

class _HeaderRow extends StatelessWidget {
  const _HeaderRow();

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 28,
      color: AppColors.bgSecondary,
      child: Row(
        children: _headers.map((h) {
          final child = Text(
            h.label,
            style: AppTextStyles.columnHeader,
            textAlign: TextAlign.center,
            overflow: TextOverflow.ellipsis,
          );
          if (h.width == 0) {
            return Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 6),
                child: child,
              ),
            );
          }
          return SizedBox(
            width: h.width,
            child: Center(child: child),
          );
        }).toList(),
      ),
    );
  }
}
