"""Escola → centro da entidade: só a coordenação manda. Pela internet ou pelo arquivo do pen drive."""
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from app import remessa as remessa_escola
from app.routers.escola import coordenacao_logada

router = APIRouter(prefix="/v1/centro", tags=["centro da entidade"])


def _config() -> dict:
    try:
        return remessa_escola.configuracao()
    except remessa_escola.SemConfiguracao as erro:
        raise HTTPException(503, str(erro)) from erro


@router.post("/enviar")
def enviar(request: Request, quem: dict = Depends(coordenacao_logada)):
    """Monta, assina e manda a remessa ao centro pela internet."""
    cfg = _config()
    if not cfg["url"]:
        raise HTTPException(503, "Escola sem CEF_CENTRO_URL: gere o arquivo e leve por pen drive.")
    escola = request.app.state.escola
    remessa = remessa_escola.montar(escola, cfg["escola_id"], cfg["chave"])
    try:
        recibo = remessa_escola.enviar(remessa, cfg["url"], cfg["chave"])
    except remessa_escola.CentroFora as erro:
        raise HTTPException(503, str(erro)) from erro
    remessa_escola.anotar_saida(escola, remessa, "internet", quem["nome"])
    return recibo


@router.get("/remessa")
def arquivo_do_pen_drive(request: Request, quem: dict = Depends(coordenacao_logada)):
    """O mesmo pacote, assinado, como arquivo para levar no pen drive."""
    cfg = _config()
    escola = request.app.state.escola
    remessa = remessa_escola.montar(escola, cfg["escola_id"], cfg["chave"])
    remessa_escola.anotar_saida(escola, remessa, "pen_drive", quem["nome"])
    nome = f"remessa-{cfg['escola_id']}-{remessa['gerada_em'][:10]}-{remessa['id'][:8]}.json"
    return Response(json.dumps(remessa, ensure_ascii=False, indent=1), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})
