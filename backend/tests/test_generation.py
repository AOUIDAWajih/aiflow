from app.ai.embeddings.base import tokenize
from app.ai.generation.llm import extractive_answer


def test_plural_and_feminine_forms_match() -> None:
    assert set(tokenize("mes commandes livrées")) & set(tokenize("ma commande livrée"))


def test_extractive_answer_falls_back_to_best_passage() -> None:
    passages = ["Les colis partent chaque matin depuis notre entrepôt de Lyon."]
    out = extractive_answer("Quand expédiez-vous ?", passages)
    assert out.text.endswith("[1]") and "entrepôt" in out.text
