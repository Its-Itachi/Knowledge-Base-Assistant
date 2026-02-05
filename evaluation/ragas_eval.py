import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

import os
from typing import Any, List, Optional

from datasets import Dataset
from dotenv import load_dotenv

from ragas import evaluate, RunConfig
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.outputs import LLMResult

from ragas.metrics import (
    context_precision,
    context_recall,
    faithfulness,
    answer_relevancy
)

from langchain_groq import ChatGroq


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY not found in .env")


class SafeGroqWrapper(LangchainLLMWrapper):
    def generate(
        self,
        prompts: List[str],
        n: int = 1,
        temperature: float = 0,
        callbacks: Optional[Any] = None,
    ) -> LLMResult:
        return self.langchain_llm.generate(
            prompts,
            n=1,
            temperature=temperature,
            callbacks=callbacks
        )

    async def agenerate(
        self,
        prompts: List[str],
        n: int = 1,
        temperature: float = 0,
        callbacks: Optional[Any] = None,
    ) -> LLMResult:
        return await self.langchain_llm.agenerate(
            prompts,
            n=1,
            temperature=temperature,
            callbacks=callbacks
        )


groq_llm = ChatGroq(
    api_key=GROQ_API_KEY,
    model_name="llama-3.1-8b-instant",
    temperature=0
)

judge = SafeGroqWrapper(groq_llm)


hf_embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
ragas_embeddings = LangchainEmbeddingsWrapper(hf_embeddings)


data = {
    "question": [
        "who is jayesh",
        "who is aditya",
        "who is tanmay",
        "jayesh education",
        "tanmay and aditya's cgpa",
        "jayesh and tanmay's interest",
        "work experience of aditya"
    ],

    "answer": [
        "Jayesh Dethe is an MSc Computer Science student at NIT Trichy with a background in Statistics from Mumbai University.",
        "Aditya Srivastava is a B.Tech Computer Science student at BIT Mesra with a CGPA of 8.7/10.0 and experience in software development.",
        "Tanmay Goel is a software engineer with 1+ year of experience in full stack web development and applied machine learning.",
        "Jayesh is pursuing an MSc in Computer Science at NIT Trichy and holds a Bachelor’s degree in Statistics.",
        "Tanmay Goel's CGPA is 9.06 and Aditya Srivastava's CGPA is 8.7/10.0.",
        "Jayesh is interested in building real-world AI systems, while Tanmay focuses on scalable ML systems and AI architectures.",
        "Aditya Srivastava worked as a Software Engineering Intern at DocuSign from May 2025 to July 2025."
    ],

    "contexts": [
        [
            "Jayesh Dethe is currently pursuing an MSc in Computer Science at NIT Trichy and has a Bachelor’s degree in Statistics from Mumbai University."
        ],
        [
            "Aditya Srivastava is pursuing a Bachelor of Technology in Computer Science and Engineering at Birla Institute Of Technology, Mesra with a CGPA of 8.7/10.0."
        ],
        [
            "Tanmay Goel is a software engineer with 1+ year of experience in full stack web development and applied machine learning."
        ],
        [
            "Jayesh is currently pursuing his MSc in Computer Science at NIT Trichy and also holds a Bachelor’s degree in Statistics."
        ],
        [
            "Tanmay Goel has a CGPA of 9.06. Aditya Srivastava has a CGPA of 8.7/10.0 till the 6th semester."
        ],
        [
            "Jayesh aims to build practical AI systems. Tanmay is focused on scalable ML systems, deployment, and AI reliability."
        ],
        [
            "Aditya Srivastava worked as a Software Engineering Intern at DocuSign between May 2025 and July 2025, improving workflow efficiency."
        ]
    ],

    "ground_truth": [
        "Jayesh Dethe is an MSc Computer Science student at NIT Trichy with a background in Statistics from Mumbai University.",
        "Aditya Srivastava is a B.Tech Computer Science student at BIT Mesra with a CGPA of 8.7/10.0.",
        "Tanmay Goel is a software engineer with experience in full stack development and applied machine learning.",
        "Jayesh Dethe is pursuing an MSc in Computer Science at NIT Trichy and holds a Bachelor’s degree in Statistics.",
        "Tanmay Goel's CGPA is 9.06 and Aditya Srivastava's CGPA is 8.7/10.0.",
        "Jayesh focuses on real-world AI systems, while Tanmay focuses on scalable ML architectures.",
        "Aditya Srivastava worked as a Software Engineering Intern at DocuSign from May 2025 to July 2025."
    ]
}

dataset = Dataset.from_dict(data)


run_config = RunConfig(
    max_retries=5,
    max_wait=60,
    max_workers=1
)


print("Running RAGAS evaluation...")

results = evaluate(
    dataset,
    metrics=[
        context_precision,
        context_recall,
        faithfulness,
        answer_relevancy
    ],
    llm=judge,
    embeddings=ragas_embeddings,
    run_config=run_config,
    raise_exceptions=False
)


print("\n========== RAGAS EVALUATION RESULTS ==========\n")
print(results)

df = results.to_pandas()
print("\nPer-question scores:\n")
print(df[["faithfulness", "context_precision", "context_recall", "answer_relevancy"]])
