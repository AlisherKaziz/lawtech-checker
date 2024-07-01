from pydantic import Field, BaseModel
from typing import List


class LawMetaData(BaseModel):
    """Datamodel for law metadata details."""

    law_title: str | None = Field(
        description="Title of the law (ex. Статья 1).")
    main_goal: str = Field(description="Main goal of the law.")
    scope: str = Field(description="Scope, to whom the law applies")
    description: str = Field(description="Law description.")
    rights_and_obligations: str = Field(
        description="Rights and obligations of participants in the law"
    )
    responsibility: str = Field(
        description="Responsibility, what are the responsibilities and who is punished when a law is violated"
    )
    peculiarities: str = Field(
        description="Peculiarities. principles, procedures, stages described in the law"
    )
    final_provisions: str = Field(description="Final provisions.")


class LawComparison(BaseModel):
    """Datamodel for law comparison details."""

    comaprison: bool = Field(
        description="True if there's inconsistency between constitution and input laws, Else otherwise."
    )
    constitution_law_title: List[str] | None = Field(
        description="Title(s) of the constitution law that input law have inconsistency with."
    )
    # input_law_title: List[str] | None = Field(
    #     description="Title(s) of the input law that inconsistent with constitution law."
    # )
    details_of_comparison: str | None = Field(
        description="Details of comaprison for inconsistency between constitution and input laws."
    )


class LawRelation(BaseModel):
    """Datamodel for law comparison details."""

    relation: bool = Field(
        description="True if there's relation between constitution and input laws, Else otherwise."
    )
    constitution_law_title: List[str] | None = Field(
        description="Title(s) of the constitution law that input law have relation to."
    )
    # input_law_title: List[str] | None = Field(
    #     description="Title(s) of the input law that related to constitution law."
    # )
    details_of_relation: str | None = Field(
        description="Details of relation between constitution and input laws."
    )
