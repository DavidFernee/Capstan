#!/usr/bin/env python3
"""Runs a free open-weight model on Capstan AI's question, for bin/capstan-ai.

    helper_model.py MODEL.gguf [TEMPERATURE] < question > reply

The model runs here, in this process (llama.cpp through llama-cpp-python); nothing is sent over the
network. The reply is the model's text as it stands: a hypothesis for the compiler and tests to
judge, never trusted. Repeatable: a fixed seed, and temperature 0 unless another is given (the
agent raises it on later rounds, so a retry is not the same answer again).
"""
import sys

from llama_cpp import Llama


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    question = sys.stdin.buffer.read().decode("utf-8", "replace")
    llm = Llama(model_path=sys.argv[1], n_ctx=8192, n_threads=4, seed=1, verbose=False)
    out = llm.create_chat_completion(
        messages=[{"role": "user", "content": question}],
        temperature=float(sys.argv[2]) if len(sys.argv) == 3 else 0.0,
        max_tokens=1024,
    )
    sys.stdout.write(out["choices"][0]["message"]["content"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
