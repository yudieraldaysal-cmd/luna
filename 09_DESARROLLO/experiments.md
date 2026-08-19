Experiment: Energy VAD

Initial silence threshold:
700 ms

Problem:
Speech was cut during natural pauses.

Solution:
1500 ms silence duration.

Problem:
Beginning of speech was lost.

Solution:
300 ms pre-buffer.

Result:
Stable capture.
Approximate transcription accuracy during testing: ~93%.

Next:
Replace Energy VAD with a proper VAD when resources allow.



Experiment: Wake word

Whisper is a temporal solution

normalization issues -> Text Normalizer

There is a phonetic problem: luna ~ lula, lurna, luna (in russian language)

A definitive solution: a dedicate acoustic detector (pending)

