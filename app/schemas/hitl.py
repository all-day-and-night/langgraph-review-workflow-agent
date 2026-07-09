from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field

# ── Response: 프론트엔드 → 에이전트 (interrupt resume 값) ──


class HumanInTheLoopAnswer(TypedDict, total=False):
    type: str
    message: str
    values: dict[str, Any]


# ── UI Schema 컴포넌트 ──


class BaseUISchema(BaseModel):
    name: str = Field(default="", description="폼 필드 이름 (values 키)")


class DivideUISchema(BaseUISchema):
    ui_type: Literal["divide"] = "divide"


class LinebreakUISchema(BaseUISchema):
    ui_type: Literal["linebreak"] = "linebreak"


class LabelUISchema(BaseUISchema):
    ui_type: Literal["label"] = "label"
    text: str


class TextUISchema(BaseUISchema):
    ui_type: Literal["text"] = "text"
    text: str


class InputUISchema(BaseUISchema):
    ui_type: Literal["input"] = "input"
    placeholder: str = ""
    disabled: bool = False
    default: str = ""


class TextAreaUISchema(BaseUISchema):
    ui_type: Literal["textarea"] = "textarea"
    placeholder: str = ""
    disabled: bool = False
    default: str = ""
    height: int = 120


class CheckboxUISchema(BaseUISchema):
    ui_type: Literal["checkbox"] = "checkbox"
    text: str
    checked: bool = False
    disabled: bool = False


class CheckboxGroupUISchema(BaseUISchema):
    ui_type: Literal["checkbox-group"] = "checkbox-group"
    items: list[CheckboxUISchema]


class ButtonUISchema(BaseUISchema):
    ui_type: Literal["button"] = "button"
    text: str
    value: str = ""
    button_type: Literal["primary", "secondary"] = "secondary"
    disabled: bool = False


class RadioUISchema(BaseUISchema):
    ui_type: Literal["radio"] = "radio"
    options: list[str]
    labels: dict[str, str] = Field(default_factory=dict)
    selected: str | None = None
    disabled: bool = False


class SelectUISchema(BaseUISchema):
    ui_type: Literal["select"] = "select"
    options: list[str]
    labels: dict[str, str] = Field(default_factory=dict)
    selected: str | None = None
    disabled: bool = False


class JsonEditorUISchema(BaseUISchema):
    ui_type: Literal["json-editor"] = "json-editor"
    default: str = "{}"
    height: int = 220
    disabled: bool = False


class DataFrameUISchema(BaseUISchema):
    ui_type: Literal["dataframe"] = "dataframe"
    columns: list[str] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)


class ExpanderUISchema(BaseUISchema):
    ui_type: Literal["expander"] = "expander"
    title: str = ""
    content: str = ""
    expanded: bool = False


HumanInTheLoopUISchema = (
    DivideUISchema
    | LinebreakUISchema
    | LabelUISchema
    | TextUISchema
    | InputUISchema
    | TextAreaUISchema
    | CheckboxUISchema
    | CheckboxGroupUISchema
    | ButtonUISchema
    | RadioUISchema
    | SelectUISchema
    | JsonEditorUISchema
    | DataFrameUISchema
    | ExpanderUISchema
)


# ── Payload: 에이전트 → 프론트엔드 (interrupt 값) ──


class HumanInTheLoopPayload(BaseModel):
    type: str = Field(description="HITL 인터럽트 유형 식별자")
    name: str = Field(default="", description="UI 폼 제목 / 식별 이름")
    message: str | None = Field(default=None, description="사용자에게 표시할 안내 메시지")
    ui_schema: list[HumanInTheLoopUISchema] | None = Field(
        default=None, description="메인 폼 UI 컴포넌트"
    )
    bottom_ui_schema: list[HumanInTheLoopUISchema] | None = Field(
        default=None, description="하단(버튼 등) UI 컴포넌트"
    )
    context: dict[str, Any] | None = Field(
        default=None, description="프론트엔드가 참조할 추가 컨텍스트 데이터"
    )


def create_hitl_payload(
    hitl_type: str,
    name: str = "",
    message: str | None = None,
    ui_schema: list[HumanInTheLoopUISchema] | None = None,
    bottom_ui_schema: list[HumanInTheLoopUISchema] | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return HumanInTheLoopPayload(
        type=hitl_type,
        name=name,
        message=message,
        ui_schema=ui_schema,
        bottom_ui_schema=bottom_ui_schema,
        context=context,
    ).model_dump(exclude_none=True)
