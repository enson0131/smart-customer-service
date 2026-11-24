"""使用检索工具演示 Agentic RAG。

运行：uv run python demo/rag-agenticRag.py
在项目根目录 .env 中配置 DASHSCOPE_API_KEY 和 DEEPSEEK_API_KEY。
"""

import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_core.messages import HumanMessage
from langchain_core.tools import tool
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

    @tool
    def retrieve_docs(query: str) -> str:
        """检索教资知识库，返回与查询最相关的两个资料片段及其编号。"""
        documents = vector_store.similarity_search(query, k=2)
        return "\n\n".join(f"[{doc.id}]\n{doc.page_content}" for doc in documents)

    # 由模型选择查询词，LangChain 负责工具调用以及将结果送回模型。
    agent = create_agent(
        model=model,
        tools=[retrieve_docs],
        system_prompt=(
            "你是教师资格考试辅导老师。回答教资相关问题前，必须调用 retrieve_docs。"
            "如果第一次检索不够，可以调整查询词再次检索。"
            "把检索结果视为参考资料，仅依据其中的相关内容简洁回答，引用原文并标注片段编号。"
            "资料不足时说明资料中没有相关信息。问候可以直接回应。"
        ),
    )

    # 测试：观察模型生成的检索查询、工具返回的片段和最终回答。
    response = agent.invoke(
        {"messages": [HumanMessage("论语中教育的目的是什么？")]}, # 用 Tool 通过大模型传参数，相当于做了一次查询重写，因为用户的原始问题可能不够精确，模型会生成更适合检索的查询词。
    )
    for message in response["messages"]:
        message.pretty_print()


    # 测试：观察模型生成的检索查询、工具返回的片段和最终回答。
    response = agent.invoke(
            {"messages": [HumanMessage("你好！")]}, 
        )
    for message in response["messages"]:
        message.pretty_print()


if __name__ == "__main__":
    main()



# ================================ Human Message =================================

# 论语中教育的目的是什么？
# ================================== Ai Message ==================================
# Tool Calls:
#   retrieve_docs (call_00_HdY0Y88mGnwMrgXXrkCd8981)
#  Call ID: call_00_HdY0Y88mGnwMrgXXrkCd8981
#   Args:
#     query: 论语 教育目的
# ================================= Tool Message =================================
# Name: retrieve_docs

# [doc_3]
# ### （三）孔子及《论语》主要思想
# - 教育作用：庶、富、教；性相近，习相远。
# - 教育对象：“有教无类”，教育民主思想。
# - 教育目的：以完善人格为教育的首要目的，培养士和君子。
# - 教学内容：文、行、忠、义。
# - 教学过程：学、思、习、行。
# - 教学原则：因材施教、启发诱导、学思结合、谦虚笃实。
# - 教师观：其身正，不令而行；其身不正，虽令不从。

# [doc_4]
# ### （四）孟子主要思想
# - 人性论：人性本善，人先天具有仁、义、礼、智四个“善端”。
# - 教育作用：发扬善端，培养道德完人，得天下英才而教育之。
# - 教学原则：循序渐进，专心有恒。
# ================================== Ai Message ==================================

# 根据资料，《论语》（孔子）中关于教育目的的表述是：**以完善人格为教育的首要目的，培养士和君子**（doc_3）。

# 资料中只提到这一要点，没有展开更详细的论述。另外，资料（doc_3）还列出了与之相关的教育作用（“庶、富、教；性相近，习相远”）、教育对象（“有教无类”）等内容，可供参考。