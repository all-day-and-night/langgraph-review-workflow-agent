from __future__ import annotations


def reset_node(state: dict) -> dict:
    """매 턴 시작 시 HITL 관련 state 필드를 초기화한다.

    HITL resume은 interrupt 지점에서 재개되므로 이 노드를 거치지 않는다.
    """
    return {
        "pending_draft": None,
        "hitl_action": None,
        "hitl_form_values": None,
    }
