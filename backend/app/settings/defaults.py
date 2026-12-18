"""Valores padrão das configurações editáveis na tela. Tudo aqui entra no cálculo determinístico da nota."""

DEFAULT_SETTINGS: dict = {
    # Pesos dos componentes (em %). A nota é normalizada pela soma, então não precisam somar 100.
    "weights": {
        "obrigatorias": 40,
        "desejaveis": 10,
        "senioridade": 15,
        "dominio": 10,
        "idioma": 15,
        "anos": 10,
    },
    # Quanto vale cada nível de competência do perfil ao cobrir um requisito.
    "skill_level_values": {"producao": 1.0, "projeto": 0.6, "estudado": 0.2},
    # Faixas: FORTE >= forte; MEDIA >= media; FRACA abaixo.
    "bands": {"forte": 75, "media": 55},
    # Penalidades fortes: multiplicam a nota final quando a condição ocorre.
    "penalties": {
        "senioridade_staff": 0.65,  # vaga staff/principal acima do seu nível
        "idioma_fluente": 0.75,  # vaga exige inglês fluente/nativo e você está 2+ níveis abaixo
    },
    # Sinônimos: chave canônica -> apelidos. Vale para competências e domínios.
    "synonyms": {
        "llm": ["large language models", "large language model", "llms"],
        "postgresql": ["postgres", "psql"],
        "machine learning": ["ml"],
        "scikit-learn": ["sklearn", "scikit learn"],
        "pytorch": ["torch"],
        "tensorflow": ["tf"],
        "aws": ["amazon web services"],
        "gcp": ["google cloud platform", "google cloud"],
        "azure": ["microsoft azure"],
        "javascript": ["js"],
        "typescript": ["ts"],
        "kubernetes": ["k8s"],
        "nlp": ["natural language processing"],
        "generative ai": ["genai", "gen ai"],
        "rag": ["retrieval augmented generation", "retrieval-augmented generation"],
        "a/b testing": ["ab testing", "a/b tests", "experimentation", "experiment design"],
        "power bi": ["powerbi"],
        "dbt": ["data build tool"],
        "spark": ["apache spark", "pyspark"],
        "airflow": ["apache airflow"],
        "statistics": ["statistical analysis", "statistical modeling", "statistical methods"],
        "saas": ["software as a service"],
        "crm": ["customer relationship management"],
        "mlops": ["ml ops"],
        "data visualization": ["dataviz", "data viz"],
        "deep learning": ["dl"],
        "finance": ["finanças", "financas", "fintech", "financial services", "banking"],
        "retail": ["varejo", "e-commerce", "ecommerce"],
        "healthcare": ["saúde", "saude", "health"],
        "sales": ["vendas"],
        "marketing": ["growth marketing"],
    },
    # Palavras-chave dos cargos-alvo: só vagas cujo TÍTULO contém uma delas seguem para o LLM.
    "keywords": [
        "machine learning",
        "ml engineer",
        "mle",
        "data scientist",
        "data science",
        "ai engineer",
        "ai/ml",
        "ml/ai",
        "applied scientist",
        "llm",
        "genai",
        "generative ai",
        "nlp",
        "mlops",
        "data analyst",
        "analytics engineer",
        "analytics analyst",
        "product analyst",
        "bi analyst",
        "business intelligence",
        "cientista de dados",
        "analista de dados",
        "engenheiro de machine learning",
        "engenheira de machine learning",
        "engenheiro de ia",
        "engenheira de ia",
        "inteligencia artificial",
    ],
    # Coleta agendada (horário local do computador).
    "schedule": {"enabled": True, "times": ["08:00"]},
    # Limite de vagas enviadas ao LLM por coleta (o resto fica PENDENTE para a próxima).
    "max_llm_per_run": 150,
}
