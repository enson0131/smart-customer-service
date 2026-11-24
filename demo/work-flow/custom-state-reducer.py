"""演示 LangGraph 如何逐步合并节点返回的状态更新。

在项目根目录运行：uv run python demo/work-flow/custom-state-reducer.py
"""

from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


def add_reducer(old: list[str], new: list[str]) -> list[str]:
    """将本步新增的节点名追加到已有执行记录。"""
    return old + new


class CustomReducerState(TypedDict):
    count: int  # 默认使用节点返回的新值
    nodes: Annotated[list[str], add_reducer]  # LangGraph 自动调用 add_reducer


def node_1(state: CustomReducerState) -> CustomReducerState:
    print(f"node_1 收到 {state}")
    return {"count": state["count"] + 1, "nodes": ["node_1"]}


def node_2(state: CustomReducerState) -> CustomReducerState:
    print(f"node_2 收到 {state}")
    return {"count": state["count"] + 1, "nodes": ["node_2"]}


if __name__ == "__main__":
    builder = StateGraph(CustomReducerState)
    builder.add_node(node_1)
    builder.add_node(node_2)
    builder.add_edge(START, "node_1")
    builder.add_edge("node_1", "node_2")
    builder.add_edge("node_2", END)

    graph = builder.compile()
    result = graph.invoke({"count": 0, "nodes": []})
    print(f"最终状态 {result}")
