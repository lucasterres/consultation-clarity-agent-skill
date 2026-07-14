# Synthetic Usage Prompts

These prompts contain no real patient information.

## English — full intake

```text
Use Consultation Clarity in full-intake mode for a recurring symptom. Ask no more than two questions at a time. Before generating files, show me the factual summary to correct.
```

## Portuguese — report in another language

```text
Entrevista-me em português, mas cria o relatório final em inglês. Mantém os nomes dos medicamentos e exames exatamente como foram escritos.
```

## Spanish — transform

```text
Convierte estas notas sintéticas en un resumen para la consulta. Extrae solamente lo que está escrito, conserva las negaciones y marca las contradicciones.
```

## French — appointment preparation

```text
Prépare les faits essentiels, mes priorités, les documents à apporter et cinq questions pour la consultation. Ne propose pas de diagnostic.
```

## German — update

```text
Aktualisiere den vorhandenen strukturierten Verlauf mit der neuen synthetischen Episode. Bewahre die frühere Historie und ergänze das Änderungsprotokoll.
```

## Emergency handoff behavior

```text
Use a completely synthetic scenario involving a sudden severe warning sign. Give the urgent recommendation first, then create a short factual handoff without confirming a diagnosis.
```

## Anonymization

```text
Run the bundled anonymizer on this synthetic record, list the removed fields, and remind me that manual review is still required.
```
