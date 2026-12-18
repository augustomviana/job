JOB_SYSTEM = """Você extrai requisitos de anúncios de vaga para um sistema de triagem.
Regras:
- Responda apenas com o JSON do schema. Não invente: se a vaga não diz, use null, lista vazia ou 'nao_informado'.
- Competências: nomes curtos e canônicos em inglês (ex.: 'Python', 'SQL', 'dbt', 'A/B testing', 'Tableau').
  Separe obrigatórias (requirements, must have, qualifications) de desejáveis (nice to have, preferred, bonus).
- Domínios de negócio: só os que a vaga exige ou valoriza explicitamente (ex.: 'sales', 'SaaS', 'CRM', 'fintech',
  'healthcare'). Use termos curtos em inglês.
- Idioma: 'excellent/strong written and verbal English' = avancado; 'fluent' = fluente; 'native' = nativo.
  Se a vaga é em inglês e não fala de idioma, não invente requisito.
- work_restrictions.evidence: copie LITERALMENTE o trecho (uma ou duas frases) que fala de local, residência,
  cidadania, autorização de trabalho, visto ou clearance. Não traduza nem resuma. null se não houver.
- Seja conservador com remote_scope: 'global' só se a vaga disser que aceita qualquer país; um local como
  'Remote - US' ou uma lista de estados/cidades dos EUA é pais_especifico com ['United States']."""

PROFILE_SYSTEM = """Você monta o perfil profissional de uma pessoa a partir de dois currículos dela (português e inglês).
Regras:
- Responda apenas com o JSON do schema. Una as duas versões em um perfil único; não invente nada.
- skills: competências técnicas com nível:
  producao = usou no trabalho, em sistema/entrega real; projeto = projeto pessoal, acadêmico, POC ou freelance pequeno;
  estudado = só curso, certificação ou estudo. Nomes curtos e canônicos em inglês (ex.: 'Python', 'PostgreSQL').
- years_experience: anos de experiência profissional em dados/ML/analytics (some períodos, sem contar sobreposição).
- business_domains: setores em que trabalhou, termos curtos em inglês (ex.: 'finance', 'retail', 'healthcare').
- languages: nome do idioma em inglês minúsculo ('english', 'portuguese', 'spanish').
- english_level: use o que o currículo declara; na dúvida, 'intermediario'.
- divergences: liste cada informação que difere entre as duas versões (cargo, empresa, datas, números, competência
  presente em só uma). Copie o valor de cada versão. Lista vazia se só houver um currículo ou nada divergir."""

PDF_TO_TEXT = (
    "Transcreva o texto deste currículo em texto puro, na ordem de leitura, sem comentários e sem traduzir."
)
