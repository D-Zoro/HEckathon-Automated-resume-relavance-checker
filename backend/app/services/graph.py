from typing import TypedDict, Dict
from langgraph.graph import StateGraph
from .parsing import parse_resume, parse_jd
from .scoring import ScoringService


class PipelineState(TypedDict, total=False):
    role: str
    jd_text: str
    resume_text: str
    jd_struct: Dict
    resume_struct: Dict
    result: Dict


class AnalysisGraph:
    def __init__(self, scorer: ScoringService):
        self.scorer = scorer

        def node_parse_jd(state: PipelineState):
            state["jd_struct"] = parse_jd(state.get("jd_text", ""), state.get("role"))
            return state

        def node_parse_resume(state: PipelineState):
            state["resume_struct"] = parse_resume(state.get("resume_text", ""))
            return state

        def node_score(state: PipelineState):
            res = self.scorer.evaluate(state["jd_struct"], state["resume_struct"])
            state["result"] = res
            return state

        g = StateGraph(PipelineState)
        g.add_node("parse_jd", node_parse_jd)
        g.add_node("parse_resume", node_parse_resume)
        g.add_node("score", node_score)
        g.set_entry_point("parse_jd")
        g.add_edge("parse_jd", "parse_resume")
        g.add_edge("parse_resume", "score")
        self.graph = g.compile()

    def run(self, inputs: PipelineState) -> PipelineState:
        return self.graph.invoke(inputs)
