import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import 'leaf.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Bitrise Build Cache Showcase — Flutter',
      theme: ThemeData(colorScheme: .fromSeed(seedColor: Colors.deepPurple)),
      home: const MyHomePage(title: 'Showcase'),
    );
  }
}

class MyHomePage extends StatefulWidget {
  const MyHomePage({super.key, required this.title});

  final String title;

  @override
  State<MyHomePage> createState() => _MyHomePageState();
}

class _MyHomePageState extends State<MyHomePage> {
  static const _channel = MethodChannel('com.showcase.flutter/greeting');
  String _nativeGreeting = 'not called yet';

  Future<void> _callNative() async {
    String greeting;
    try {
      final result = await _channel.invokeMethod<String>('getGreeting');
      greeting = result ?? 'null';
    } on PlatformException catch (e) {
      greeting = 'error: ${e.message}';
    }
    setState(() => _nativeGreeting = greeting);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Theme.of(context).colorScheme.inversePrimary,
        title: Text(widget.title),
      ),
      body: Center(
        child: Column(
          mainAxisAlignment: .center,
          children: [
            Text('leaf: $leafValue'),
            Text('native: $_nativeGreeting'),
          ],
        ),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _callNative,
        tooltip: 'Call native',
        child: const Icon(Icons.phone_android),
      ),
    );
  }
}
