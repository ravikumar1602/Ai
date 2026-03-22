import 'dart:async';

import 'package:flutter/material.dart';

import '../websocket_service.dart';

class AlertsScreen extends StatefulWidget {
  const AlertsScreen(this.socket, {super.key});

  final JarvisSocket socket;

  @override
  State<AlertsScreen> createState() => _AlertsScreenState();
}

class _AlertsScreenState extends State<AlertsScreen> {
  List<Map<String, dynamic>> _alerts = const [];
  StreamSubscription<Map<String, dynamic>>? _subscription;
  bool _isLoading = true;
  String? _error;

  @override
  void initState() {
    super.initState();

    final initialMessage = widget.socket.lastMessage;
    if (initialMessage?["type"]?.toString() == "alerts") {
      _alerts = _coerceAlerts(initialMessage?["alerts"]);
      _isLoading = false;
    }

    _subscription = widget.socket.stream.listen(
      (data) {
        if (data["type"]?.toString() != "alerts") {
          return;
        }

        if (!mounted) {
          return;
        }

        setState(() {
          _alerts = _coerceAlerts(data["alerts"]);
          _isLoading = false;
          _error = null;
        });
      },
      onError: (error) {
        if (!mounted) {
          return;
        }

        setState(() {
          _isLoading = false;
          _error = error.toString();
        });
      },
    );

    _refreshAlerts();
  }

  @override
  void dispose() {
    _subscription?.cancel();
    super.dispose();
  }

  Future<void> _refreshAlerts() async {
    if (!widget.socket.isConnected) {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _error = "JARVIS app is not connected to the server.";
        });
      }
      return;
    }

    if (mounted) {
      setState(() {
        _isLoading = true;
        _error = null;
      });
    }

    widget.socket.requestAlerts();
    await Future<void>.delayed(const Duration(milliseconds: 250));
  }

  List<Map<String, dynamic>> _coerceAlerts(dynamic rawAlerts) {
    if (rawAlerts is! List) {
      return const [];
    }

    return rawAlerts
        .whereType<Map>()
        .map((alert) => Map<String, dynamic>.from(alert))
        .toList();
  }

  String _formatCapturedAt(String? value) {
    if (value == null || value.isEmpty) {
      return "Time unavailable";
    }

    final parsed = DateTime.tryParse(value);
    if (parsed == null) {
      return value;
    }

    final local = parsed.toLocal();
    const months = [
      "Jan",
      "Feb",
      "Mar",
      "Apr",
      "May",
      "Jun",
      "Jul",
      "Aug",
      "Sep",
      "Oct",
      "Nov",
      "Dec",
    ];

    final day = local.day.toString().padLeft(2, "0");
    final hour = local.hour.toString().padLeft(2, "0");
    final minute = local.minute.toString().padLeft(2, "0");

    return "$day ${months[local.month - 1]} ${local.year}, $hour:$minute";
  }

  String _imageUrlFor(Map<String, dynamic> alert) {
    final imagePath = alert["image_path"]?.toString();
    if (imagePath != null && imagePath.isNotEmpty) {
      return widget.socket.mediaUrl(imagePath);
    }

    final filename = alert["filename"]?.toString();
    if (filename != null && filename.isNotEmpty) {
      return widget.socket.alertImageUrl(filename);
    }

    return "";
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Alerts"),
        actions: [
          IconButton(
            onPressed: _refreshAlerts,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _refreshAlerts,
        child: _buildBody(context),
      ),
    );
  }

  Widget _buildBody(BuildContext context) {
    if (_isLoading && _alerts.isEmpty) {
      return ListView(
        children: [
          const SizedBox(height: 220),
          const Center(child: CircularProgressIndicator()),
        ],
      );
    }

    if (_error != null && _alerts.isEmpty) {
      return ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const SizedBox(height: 120),
          Icon(
            Icons.wifi_off,
            size: 56,
            color: Theme.of(context).colorScheme.error,
          ),
          const SizedBox(height: 16),
          Text(
            "Unable to load alerts",
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          Text(
            _error!,
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      );
    }

    if (_alerts.isEmpty) {
      return ListView(
        padding: const EdgeInsets.all(24),
        children: [
          const SizedBox(height: 120),
          Icon(
            Icons.notifications_none,
            size: 56,
            color: Theme.of(context).colorScheme.primary,
          ),
          const SizedBox(height: 16),
          Text(
            "No alerts yet",
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 8),
          Text(
            "Unknown-person snapshots will appear here after JARVIS captures them.",
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium,
          ),
        ],
      );
    }

    return ListView.separated(
      padding: const EdgeInsets.all(16),
      itemCount: _alerts.length,
      separatorBuilder: (_, __) => const SizedBox(height: 16),
      itemBuilder: (_, index) {
        final alert = _alerts[index];
        final imageUrl = _imageUrlFor(alert);
        final cameraId = alert["camera_id"];

        return Card(
          clipBehavior: Clip.antiAlias,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (imageUrl.isNotEmpty)
                AspectRatio(
                  aspectRatio: 16 / 9,
                  child: Image.network(
                    imageUrl,
                    fit: BoxFit.cover,
                    errorBuilder: (_, __, ___) {
                      return const Center(
                        child: Text("Alert image unavailable"),
                      );
                    },
                    loadingBuilder: (context, child, loadingProgress) {
                      if (loadingProgress == null) {
                        return child;
                      }

                      return const Center(
                        child: CircularProgressIndicator(),
                      );
                    },
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                child: Text(
                  cameraId is int
                      ? "Unknown person detected on Camera ${cameraId + 1}"
                      : "Unknown person detected",
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
                child: Text(
                  _formatCapturedAt(alert["captured_at"]?.toString()),
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                child: Text(
                  alert["filename"]?.toString() ?? "Alert snapshot",
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
