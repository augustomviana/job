from typing import Literal

from pydantic import BaseModel, Field

SkillLevel = Literal["producao", "projeto", "estudado"]
LanguageLevel = Literal["basico", "intermediario", "avancado", "fluente", "nativo"]
Seniority = Literal["junior", "pleno", "senior", "staff", "principal"]


class ProfileSkill(BaseModel):
    name: str = Field(description="Nome da competência, curto (ex.: 'Python', 'PostgreSQL', 'dbt').")
    level: SkillLevel = Field(
        description="producao = usou em produção no trabalho; projeto = projeto pessoal/acadêmico/POC; "
        "estudado = só curso ou estudo."
    )


class ProfileLanguage(BaseModel):
    language: str
    level: LanguageLevel


class Profile(BaseModel):
    name: str | None = None
    current_title: str | None = None
    seniority: Seniority = Field(default="senior", description="Senioridade atual estimada.")
    years_experience: float = Field(default=0, description="Anos de experiência profissional na área de dados/ML.")
    skills: list[ProfileSkill] = Field(default_factory=list)
    business_domains: list[str] = Field(
        default_factory=list, description="Domínios de negócio em que trabalhou (ex.: 'finanças', 'varejo', 'saúde')."
    )
    languages: list[ProfileLanguage] = Field(default_factory=list)
    english_level: LanguageLevel = Field(default="intermediario")
    location: str | None = None


class Divergence(BaseModel):
    field: str = Field(description="O que diverge (ex.: 'cargo na empresa X', 'data de início', 'anos de experiência').")
    pt_value: str
    en_value: str


class ProfileExtraction(BaseModel):
    profile: Profile
    divergences: list[Divergence] = Field(default_factory=list)
