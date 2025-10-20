#!/usr/bin/env python3
import rospy
import scipy.signal
from collections import deque
from std_msgs.msg import String, Int16MultiArray, UInt8
from audio_common_msgs.msg import AudioData
import scipy.io.wavfile as wavfile
import numpy as np
import whisper
from pydub import AudioSegment
import io, time
from std_msgs.msg import Bool

class WhisperTranscriber:
    def __init__(self):
        # Initialize the node
        rospy.init_node('whisper_node')
        model_path = "/home/dtc/.cache/whisper/small.pt"  # point to cached model
        self.model = whisper.load_model(model_path)
        self.sample_rate = rospy.get_param('sample_rate', 48000)
        self.waiting_time = 3
        self.buffer_seconds = 10
        self.buffering = False
        self.buffer_size = self.sample_rate * self.buffer_seconds
        self.audio_buffer = deque(maxlen=self.buffer_size)
        self.all_bytes = bytearray()
        # Set up ROS pub/sub
        self.pub = rospy.Publisher('/whisperer/text', String, queue_size=10)
        rospy.Subscriber('/audio/audio', AudioData, self.audio_callback)
        rospy.Subscriber('/speaker/done_talking', Bool, self.speaker_callback)
        self.trigger_sub = rospy.Subscriber("/jackal_teleop/trigger", UInt8, self.triggerCallback)
        self.trigger_ = -1
        rospy.loginfo("[WHISPER NODE]: Started. Buffering audio and waiting for trigger.")
        rospy.spin()
        
    def triggerCallback(self, msg):
        self.trigger_ = (self.trigger_ + 1) % 3

    def audio_callback(self, msg):
        if self.buffering:
            self.all_bytes.extend(msg.data)
        
    def speaker_callback(self, msg):    
        rospy.loginfo("[WHISPER NODE]: Message finished playing on speaker.")
        if self.trigger_ == 2:
            self.buffering = True
            rospy.loginfo("[WHISPER NODE]: Transcribing the next 10 seconds of audio.")
            rospy.sleep(self.buffer_seconds)
            try:
                output_mp3="/tmp/output.mp3"
                with open(output_mp3, "wb") as f:
                    f.write(self.all_bytes)
                audio_segment = AudioSegment.from_file(output_mp3, format="mp3")
                audio = np.array(audio_segment.get_array_of_samples()).astype(np.float32) / 32768.0
                # Prepare audio data
                audio_resampled = scipy.signal.resample_poly(audio, 16000, self.sample_rate)
                wavfile.write("/tmp/test_audio.wav", 16000, audio_resampled)
                # Transcribe
                result = self.model.transcribe(audio_resampled, fp16=False)
                text = result.get('text', '').strip()
                if text:
                    rospy.loginfo(f"[WHISPER NODE]: Transcribed: {text}")
                    self.pub.publish(text)
            except Exception as e:
                rospy.logerr(f"[WHISPER NODE]: Transcription failed: {e}")
            self.all_bytes.clear()
            self.buffering = False
    

if __name__ == '__main__':
    WhisperTranscriber()

