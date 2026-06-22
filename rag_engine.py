import os
from dotenv import load_dotenv
from openai import OpenAI
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import SentenceTransformerEmbeddings

from data_loader import fetch_all_documents

load_dotenv()

# OpenRouter client
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

embeddings = SentenceTransformerEmbeddings(
    model_name="all-MiniLM-L6-v2"
)


def load_and_index_data():
    print("Fetching data from Supabase...")

    raw_docs = fetch_all_documents()
    print(f"Fetched {len(raw_docs)} documents")

    lc_docs = [
        Document(
            page_content=doc["content"],
            metadata=doc["metadata"]
        )
        for doc in raw_docs
    ]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=80,
        separators=["\n\n", "\n", ".", " "]
    )

    chunks = splitter.split_documents(lc_docs)
    print(f"Created {len(chunks)} chunks")

    vectordb = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory="./chroma_db"
    )

    print("Vector DB ready")
    return vectordb


def get_answer(vectordb, question: str):
    docs = vectordb.similarity_search(question, k=4)

    if not docs:
        return "I could not find information about that. Please contact us via the enquiry form.", []

    context = "\n\n".join([doc.page_content for doc in docs])

    response = client.chat.completions.create(
        model="openrouter/free",
        messages=[
            {
                "role": "system",
                "content": """You are a helpful assistant for Aachari International Exim Pvt Ltd, 
an agricultural export company from Tamil Nadu, India.
Answer the customer's question using ONLY the information provided in the context.
Be concise, friendly, and professional.
If the information is not in the context, say: Please contact us via our enquiry form for more details."""
            },
            {
                "role": "user",
                "content": f"""Context:
{context}

Customer Question: {question}

Answer:"""
            }
        ]
    )

    answer = response.choices[0].message.content

    sources = [
        {
            "source": doc.metadata.get("source", ""),
            "product": doc.metadata.get("product_name", ""),
            "content": doc.page_content[:200]
        }
        for doc in docs
    ]

    return answer, sources