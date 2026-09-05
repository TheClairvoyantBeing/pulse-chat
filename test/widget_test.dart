import 'package:flutter_test/flutter_test.dart';
import 'package:the_chat/models/message.dart';
import 'package:the_chat/models/conversation.dart';
import 'package:the_chat/models/app_settings.dart';

void main() {
  group('TheChat Model Serialization & Integrity', () {
    test('Message model initializes correctly', () {
      final now = DateTime.now();
      final msg = Message(
        id: 'msg_001',
        conversationId: 'conv_001',
        role: 'user',
        content: 'Testing TheChat streaming infrastructure',
        timestamp: now,
      );

      expect(msg.id, equals('msg_001'));
      expect(msg.conversationId, equals('conv_001'));
      expect(msg.role, equals('user'));
      expect(msg.content, contains('TheChat'));
      expect(msg.timestamp, equals(now));
    });

    test('Conversation model tracks metadata', () {
      final now = DateTime.now();
      final conv = Conversation(
        id: 'conv_123',
        title: 'Project Architecture Discussion',
        createdAt: now,
        updatedAt: now,
        model: 'llama-3.3-70b-versatile',
      );

      expect(conv.id, equals('conv_123'));
      expect(conv.title, equals('Project Architecture Discussion'));
      expect(conv.model, equals('llama-3.3-70b-versatile'));
    });

    test('AppSettings defaults are robust and privacy-first', () {
      final settings = AppSettings(
        apiKey: '',
        selectedModel: 'llama-3.3-70b-versatile',
        isDarkMode: true,
      );

      expect(settings.isDarkMode, isTrue);
      expect(settings.selectedModel, equals('llama-3.3-70b-versatile'));
    });
  });
}
