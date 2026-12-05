import numpy as np
import onnxruntime


class SileroModel:

    def __init__(self, model_path):

        options = onnxruntime.SessionOptions()

        options.intra_op_num_threads = 1

        options.inter_op_num_threads = 1

        self.session = onnxruntime.InferenceSession(
            str(model_path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def new_stream(self):

        return SileroStream(self.session)


class SileroStream:

    def __init__(self, session):

        self.session = session

        self.reset()

    def reset(self):

        self.hidden = np.zeros((2, 1, 64), dtype=np.float32)

        self.cell = np.zeros((2, 1, 64), dtype=np.float32)

    def probability(self, frame):

        inputs = {
            "x": frame.reshape(1, -1).astype(np.float32),
            "h": self.hidden,
            "c": self.cell,
        }

        output, self.hidden, self.cell = self.session.run(None, inputs)

        return float(output[0][0])
