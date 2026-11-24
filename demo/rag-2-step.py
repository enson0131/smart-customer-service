"""演示 2-Step RAG：先检索 Markdown，再根据检索片段生成答案。

运行：uv run python demo/rag-2-step.py
在项目根目录 .env 中配置 DASHSCOPE_API_KEY 和 DEEPSEEK_API_KEY。
"""

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain.messages import HumanMessage
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import MarkdownHeaderTextSplitter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# 支持直接运行 demo 脚本时导入项目的模型配置。
sys.path.insert(0, str(PROJECT_ROOT))

from service.model.deepseek import configured_model


def build_vector_store(source_path: Path) -> InMemoryVectorStore:
    """按三级标题切分 Markdown，保留标题并建立内存向量索引。"""
    splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "H1"), ("##", "H2"), ("###", "H3")],
        strip_headers=False,
    )
    documents = splitter.split_text(source_path.read_text(encoding="utf-8"))
    for i, document in enumerate(documents, start=1):
        document.id = f"doc_{i}"

    vector_store = InMemoryVectorStore(DashScopeEmbeddings(model="text-embedding-v4"))
    vector_store.add_documents(documents)
    return vector_store


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env")
    model = configured_model()
    vector_store = build_vector_store(PROJECT_ROOT / "resources/评估.md")

    @dynamic_prompt
    def rag_prompt(request: ModelRequest) -> str:
        # 第一步：使用用户问题向量检索最相关的两个片段。
        question = request.messages[-1].text
        documents = vector_store.similarity_search(question, k=2)
        context = "\n\n".join(f"[{doc.id}]\n{doc.page_content}" for doc in documents)
        print(f"问题：{question}\n\n检索到的片段：\n{context}\n")

        return (
            "你是教师资格考试辅导老师。请仅依据下面的资料简洁回答问题，"
            "引用相关原文并标注片段编号。若资料不足，请回答“资料中没有相关信息”。\n\n"
            f"参考资料：\n{context}"
        )

    # 第二步：将检索片段注入系统提示词，由 DeepSeek 生成回答。
    agent = create_agent(model=model, middleware=[rag_prompt])
    result = agent.invoke({"messages": [HumanMessage("论语中教育的目的是什么？")]})
    print(f"回答：{result['messages'][-1].text}")


if __name__ == "__main__":
    main()
