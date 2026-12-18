from typing import Literal

from pydantic import BaseModel, Field, PrivateAttr

from ..profile.schemas import LanguageLevel

JobSeniority = Literal["junior", "pleno", "senior", "staff", "principal", "nao_informado"]


class LanguageRequirement(BaseModel):
    language: str = Field(description="Idioma exigido, em inglês minúsculo (ex.: 'english', 'portuguese', 'spanish').")
    level: LanguageLevel = Field(
        description="basico, intermediario, avancado (ex.: 'strong/excellent English communication'), "
        "fluente ('fluent'), nativo ('native')."
    )
    required: bool = Field(description="true se obrigatório; false se apenas desejável.")


class WorkRestrictions(BaseModel):
    remote_scope: Literal["global", "latam", "brasil", "pais_especifico", "nao_informado"] = Field(
        description="De onde a pessoa pode trabalhar. global = qualquer lugar; latam = América Latina; "
        "pais_especifico = um ou mais países fora disso (ex.: só EUA); nao_informado = a vaga não diz."
    )
    allowed_countries: list[str] = Field(
        default_factory=list, description="Países/regiões permitidos, se listados (ex.: ['United States'])."
    )
    requires_citizenship: bool = Field(description="Exige cidadania de algum país.")
    requires_work_authorization_in: list[str] = Field(
        default_factory=list, description="Países onde exige autorização de trabalho prévia (ex.: ['United States'])."
    )
    requires_security_clearance: bool = Field(description="Exige ou pede capacidade de obter clearance de governo.")
    visa_sponsorship: Literal["oferece", "nao_oferece", "nao_informado"]
    evidence: str | None = Field(
        default=None,
        description="Trecho LITERAL da vaga, copiado sem alterar, que fundamenta a restrição de local/autorização.",
    )


class JobRequirements(BaseModel):
    title: str
    company: str | None = None
    seniority: JobSeniority = Field(
        description="Nível da vaga. 'Staff', 'Principal', 'Lead/Tech Lead' => staff/principal; 'Senior' => senior; "
        "'Mid/II' => pleno. Níveis numéricos internos (ex.: 'Engineer 6' na Netflix, L6) devem ser mapeados pelo "
        "escopo descrito (L6+ costuma ser staff)."
    )
    years_experience_min: float | None = Field(default=None, description="Mínimo de anos exigidos, se citado.")
    required_skills: list[str] = Field(
        default_factory=list,
        description="Competências técnicas OBRIGATÓRIAS, curtas e canônicas (ex.: 'Python', 'SQL', 'A/B testing').",
    )
    preferred_skills: list[str] = Field(default_factory=list, description="Competências desejáveis (nice to have).")
    business_domains: list[str] = Field(
        default_factory=list,
        description="Domínios de negócio que a vaga exige ou valoriza (ex.: 'sales', 'SaaS', 'CRM', 'fintech'). "
        "Vazio se for genérico.",
    )
    language_requirements: list[LanguageRequirement] = Field(default_factory=list)
    work_restrictions: WorkRestrictions
    work_mode: Literal["remoto", "hibrido", "presencial", "nao_informado"]
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: Literal["hora", "mes", "ano", "nao_informado"] | None = None

    _usage: dict = PrivateAttr(default_factory=dict)
