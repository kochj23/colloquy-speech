# Copyright 2010 James Tatum
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.
'''Tests for the message-queueing behaviour added for issue #6.

The queue/ordering logic (SpeechQueue) is intentionally free of any ObjC or
Colloquy dependency, so it can be exercised here without the runtime. Anything
that actually talks to NSSpeechSynthesizer or the Colloquy `view`/`message`
objects (say(), load(), processIncomingMessage(), ...) is runtime bound and is
NOT covered here.

Importing speech.py does require PyObjC (import objc / Foundation / AppKit),
which is available on macOS; if it is missing the tests are skipped rather
than reported as failures.
'''
import unittest

try:
   import speech
   from speech import SpeechQueue
   HAVE_PYOBJC = True
except ImportError:
   HAVE_PYOBJC = False


@unittest.skipUnless(HAVE_PYOBJC, 'PyObjC (objc/Foundation/AppKit) not available')
class SpeechQueueTestCase(unittest.TestCase):
   def setUp(self):
      self.spoken = []
      self.queue = SpeechQueue(self.spoken.append)

   def testFirstMessageSpeaksImmediately(self):
      self.queue.enqueue('one')
      self.assertEqual(self.spoken, ['one'])

   def testLaterMessagesAreQueuedNotInterrupting(self):
      # While the first message is "speaking" (no finished() yet) the rest
      # must wait instead of talking over it.
      self.queue.enqueue('one')
      self.queue.enqueue('two')
      self.queue.enqueue('three')
      self.assertEqual(self.spoken, ['one'])

   def testMessagesSpeakInFifoOrderAsEachFinishes(self):
      self.queue.enqueue('one')
      self.queue.enqueue('two')
      self.queue.enqueue('three')
      self.queue.finished()
      self.assertEqual(self.spoken, ['one', 'two'])
      self.queue.finished()
      self.assertEqual(self.spoken, ['one', 'two', 'three'])
      # Draining the queue leaves it idle; an extra finished() is harmless.
      self.queue.finished()
      self.assertEqual(self.spoken, ['one', 'two', 'three'])

   def testEnqueueAfterDrainSpeaksImmediately(self):
      self.queue.enqueue('one')
      self.queue.finished()
      self.queue.enqueue('two')
      self.assertEqual(self.spoken, ['one', 'two'])

   def testFinishedOnEmptyQueueIsNoOp(self):
      self.queue.finished()
      self.assertEqual(self.spoken, [])


@unittest.skipUnless(HAVE_PYOBJC, 'PyObjC (objc/Foundation/AppKit) not available')
class DelegateReloadTestCase(unittest.TestCase):
   def testReloadDoesNotReRegisterObjCClass(self):
      # Regression test for the "/reload plugins" pitfall in issue #6:
      # re-executing the module (as Colloquy does on reload) must not raise
      # "ColloquySpeechDelegate is overriding existing Objective-C class".
      import importlib
      importlib.reload(speech)  # would raise if the class were redefined
      self.assertTrue(hasattr(speech, 'ColloquySpeechDelegate'))


if __name__ == '__main__':
   unittest.main()
