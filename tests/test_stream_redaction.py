import unittest
from backend.core.stream_redaction import RedactionPolicy


class RedactionTests(unittest.TestCase):
    def test_every_split_and_separate_channels(self):
        for secret in ['synthetic-key-123', 'secret with spaces\nand newline']:
            for split in range(len(secret)+1):
                stream=RedactionPolicy((secret,)).stream()
                output=stream.feed('hello '+secret[:split])+stream.feed(secret[split:]+' world')+stream.finish()
                self.assertNotIn(secret,output)
                self.assertIn('hello',output)

    def test_patterns_projection_and_limits(self):
        policy=RedactionPolicy(())
        self.assertNotIn('abc123',policy.text('Authorization: Bearer abc123'))
        self.assertEqual(policy.project({'password':'abc123'})['password'],'[REDACTED]')
        stream=policy.stream()
        output=''.join(stream.feed('x'*100) for _ in range(400))+stream.finish()
        self.assertLess(len(output),2000)
        RedactionPolicy(('a'*16384,))
        with self.assertRaises(ValueError): RedactionPolicy(('a'*16385,))

    def test_incomplete_prefix_is_not_flushed(self):
        stream=RedactionPolicy(('synthetic-secret',)).stream()
        self.assertNotIn('synthetic-sec',stream.feed('prefix synthetic-sec')+stream.finish())

    def test_repeated_secret_at_publication_cut(self):
        secret='synthetic secret value'
        text=secret+' '+('safe '*20)+secret+' '+('safe '*80)
        for size in range(1,100):
            stream=RedactionPolicy((secret,)).stream()
            output=''.join(stream.feed(text[i:i+size]) for i in range(0,len(text),size))+stream.finish()
            self.assertNotIn(secret,output)

    def test_repeated_secret_in_130_character_chunks(self):
        secret='synthetic secret value'
        text=(secret+' ')*100
        stream=RedactionPolicy((secret,)).stream()
        output=''.join(stream.feed(text[i:i+130]) for i in range(0,len(text),130))+stream.finish()
        self.assertNotIn(secret,output)
