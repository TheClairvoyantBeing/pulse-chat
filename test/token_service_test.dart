import 'package:flutter_test/flutter_test.dart';
import 'package:the_chat/models/message.dart';
import 'package:the_chat/services/token_service.dart';

void main() {
  group('TokenService Tests', () {
    late TokenService tokenService;

    setUp(() {
      tokenService = TokenService(maxTokens: 4096);
    });

    test('Estimates tokens accurately based on character count heuristic', () async {
      final messages = [
        Message(
          id: '1',
          conversationId: 'c1',
          role: 'system',
          content: 'You are a helpful assistant.',
          timestamp: DateTime.now(),
        ),
        Message(
          id: '2',
          conversationId: 'c1',
          role: 'user',
          content: 'Hello world!',
          timestamp: DateTime.now(),
        ),
      ];

      final count = await tokenService.checkUsage(messages, 'test_key');
      expect(count, greaterThan(0));
    });

    test('Optimizes context by preserving system messages and trimming old messages', () {
      final messages = <Message>[
        Message(
          id: 'sys',
          conversationId: 'c1',
          role: 'system',
          content: 'System instruction',
          timestamp: DateTime.now(),
        ),
      ];

      // Add 25 user messages
      for (int i = 0; i < 25; i++) {
        messages.add(
          Message(
            id: 'msg_$i',
            conversationId: 'c1',
            role: i % 2 == 0 ? 'user' : 'assistant',
            content: 'Message $i content',
            timestamp: DateTime.now(),
          ),
        );
      }

      expect(messages.length, 26);
      final optimized = tokenService.optimizeContext(messages);

      // System message is retained
      expect(optimized.any((m) => m.role == 'system'), isTrue);
      // Overall list is trimmed
      expect(optimized.length, lessThanOrEqualTo(21));
    });
  });
}
