# Worker de jobs determinísticos

No piloto, os jobs determinísticos (validação de uploads, dossiê, montagem
DOCX/PDF, validação) executam no mesmo processo do Remote MCP — as
ferramentas longas retornam `job_id` imediatamente e gravam checkpoints no
store, então um worker separado não é necessário no volume atual.

Este diretório reserva o ponto de extensão para separar o worker quando o
volume exigir (mesmo contrato: ler jobs `PENDING` do store, executar etapas
idempotentes por checkpoint, nunca depender da VM local).

Regra permanente: o worker não faz raciocínio jurídico nem chama API paga de
modelo — tudo que exigir inteligência generativa volta ao Fable.
