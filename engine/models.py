from pydantic import Field, BaseModel


class LawMetadata(BaseModel):
    """Datamodel for law metadata details."""

    law_title: str | None = Field(description="Title of the law.")
    main_goal: str = Field(description="Main goal of the law.")
    scope: str = Field(description="Scope, to whom the law applies")
    description: str = Field(description="Law description.")
    rights_and_obligations: str = Field(
        description="Rights and obligations of participants in the law"
    )
    responsibility: str = Field(
        description="Responsibility, who is responsible when the law is broken"
    )
    peculiarities: str = Field(
        description="Peculiarities. principles, procedures, stages described in the law"
    )
    final_provisions: str = Field(description="Final provisions.")
