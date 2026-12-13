import 'package:flutter_test/flutter_test.dart';
import 'package:jalase_negar/features/meetings/data/meeting.dart';
import 'package:jalase_negar/features/meetings/data/meeting_repository.dart';

import 'people/people_test_support.dart';

void main() {
  test('offline recovery commits once and rejects an unfinished recording', () async {
    final (db, dir) = await openTestDb();
    addTearDown(() async {
      await db.db.close();
      await dir.delete(recursive: true);
    });
    final repo = MeetingRepository(db);
    final meeting = Meeting(
      id: 'recorded',
      title: 'جلسه',
      createdAt: DateTime(2026, 1, 1),
      duration: const Duration(seconds: 1),
      audioPath: '/local/recorded.wav',
      sampleRate: 16000,
      channels: 1,
      status: MeetingStatus.recorded,
    );
    final unfinished = meeting.copyWith(recordingState: 'recording');
    await repo.insert(unfinished);
    const first = [Segment(channel: 0, startMs: 0, endMs: 700, text: 'سلام')];
    const second = [Segment(channel: 0, startMs: 0, endMs: 700, text: 'دوباره')];

    expect(await repo.saveRecoveredTranscript(unfinished, first, 'tinyasr'), isFalse);
    await db.db.update('meetings', {'recording_state': 'finished'});
    expect(await repo.saveRecoveredTranscript(meeting, first, 'tinyasr'), isTrue);
    expect(await repo.saveRecoveredTranscript(meeting, second, 'tinyasr'), isFalse);
    expect((await repo.segments(meeting.id)).single.text, 'سلام');
    expect((await repo.byId(meeting.id))?.status, MeetingStatus.transcribed);
  });
}
