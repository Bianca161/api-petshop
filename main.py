import logging
from datetime import date
from typing import Optional

from fastapi import FastAPI, HTTPException, Path, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mysql.connector import Error as MySQLError
from pydantic import BaseModel

from database import executar_sql

app = FastAPI(title="API Pet Shop — Desenvolvimento Web II")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EnderecoIn(BaseModel):
    rua: Optional[str] = None
    numero: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    cep: Optional[str] = None


class TutorIn(BaseModel):
    nome: str
    telefone: str
    cpf_cnpj: Optional[str] = None
    email: Optional[str] = None
    data_nascimento: Optional[str] = None
    data: Optional[str] = None
    endereco: Optional[EnderecoIn] = None


class PetIn(BaseModel):
    nome: str
    especie: str
    tutor_id: Optional[int] = None
    tutorId: Optional[int] = None


@app.exception_handler(MySQLError)
def erro_de_banco(request: Request, exc: MySQLError):
    logging.getLogger("uvicorn.error").error("Erro no MySQL: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Não foi possível acessar o banco de dados."},
    )


def formatar_data_nascimento(valor):
    if valor is None or valor == "":
        return None
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, str):
        try:
            return date.fromisoformat(valor).isoformat()
        except ValueError:
            return valor
    return valor


def representar_tutor(tutor):
    return {
        "id": tutor["id"],
        "nome": tutor["nome"],
        "telefone": tutor["telefone"],
        "cpf_cnpj": tutor["cpf_cnpj"],
        "email": tutor["email"],
        "data_nascimento": formatar_data_nascimento(tutor["data_nascimento"]),
        "endereco": {
            "rua": tutor["rua"],
            "numero": tutor["numero"],
            "bairro": tutor["bairro"],
            "cidade": tutor["cidade"],
            "estado": tutor["estado"],
            "cep": tutor["cep"],
        },
    }


def representar_pet(pet):
    return {
        "id": pet["id"],
        "nome": pet["nome"],
        "especie": pet["especie"],
        "tutor_id": pet["tutor_id"],
    }


@app.get("/tutores")
def listar_tutores():
    sql = """
        SELECT id, nome, telefone, cpf_cnpj, email, data_nascimento,
               rua, numero, bairro, cidade, estado, cep
        FROM tutores
        ORDER BY id
    """
    tutores = executar_sql(sql)

    return {
        "dados": [representar_tutor(tutor) for tutor in tutores],
        "didatica": {"sql": sql.strip(), "parametros": []},
    }


@app.get("/tutores/{tutor_id}")
def consultar_tutor(tutor_id: int = Path(gt=0)):
    sql = """
        SELECT id, nome, telefone, cpf_cnpj, email, data_nascimento,
               rua, numero, bairro, cidade, estado, cep
        FROM tutores
        WHERE id = %s
    """
    parametros = (tutor_id,)
    tutores = executar_sql(sql, parametros)

    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    return {
        "dados": representar_tutor(tutores[0]),
        "didatica": {"sql": sql.strip(), "parametros": list(parametros)},
    }


@app.post("/tutores", status_code=201)
def criar_tutor(tutor: TutorIn):
    end = tutor.endereco or EnderecoIn()
    data_nasc = formatar_data_nascimento(tutor.data_nascimento or tutor.data)

    sql = """
        INSERT INTO tutores (
            nome, telefone, cpf_cnpj, email, data_nascimento,
            rua, numero, bairro, cidade, estado, cep
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    parametros = (
        tutor.nome,
        tutor.telefone,
        tutor.cpf_cnpj,
        tutor.email,
        data_nasc,
        end.rua,
        end.numero,
        end.bairro,
        end.cidade,
        end.estado,
        end.cep,
    )
    resultado = executar_sql(sql, parametros, commit=True)
    novo_id = resultado["lastrowid"]

    return {
        "dados": {
            "id": novo_id,
            "nome": tutor.nome,
            "telefone": tutor.telefone,
            "cpf_cnpj": tutor.cpf_cnpj,
            "email": tutor.email,
            "data_nascimento": data_nasc,
            "endereco": end.model_dump(),
        },
        "didatica": {"sql": sql.strip(), "parametros": list(parametros)},
    }


@app.delete("/tutores/{tutor_id}")
def excluir_tutor(tutor_id: int = Path(gt=0)):
    sql = "DELETE FROM tutores WHERE id = %s"
    parametros = (tutor_id,)
    res = executar_sql(sql, parametros, commit=True)
    if res["rowcount"] == 0:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")
    return {"dados": {"id": tutor_id, "removido": True}}


@app.get("/pets")
def listar_pets():
    sql = "SELECT id, nome, especie, tutor_id FROM pets ORDER BY id"
    pets = executar_sql(sql)

    return {
        "dados": [representar_pet(pet) for pet in pets],
        "didatica": {"sql": sql, "parametros": []},
    }


@app.get("/pets/{pet_id}")
def consultar_pet(pet_id: int = Path(gt=0)):
    sql = "SELECT id, nome, especie, tutor_id FROM pets WHERE id = %s"
    parametros = (pet_id,)
    pets = executar_sql(sql, parametros)

    if not pets:
        raise HTTPException(status_code=404, detail="Pet não encontrado")

    return {
        "dados": representar_pet(pets[0]),
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.post("/pets", status_code=201)
def criar_pet(pet: PetIn):
    id_tutor = pet.tutor_id if pet.tutor_id is not None else pet.tutorId
    if not id_tutor:
        raise HTTPException(status_code=400, detail="tutor_id é obrigatório")

    tutores = executar_sql("SELECT id FROM tutores WHERE id = %s", (id_tutor,))
    if not tutores:
        raise HTTPException(status_code=404, detail="Tutor não encontrado")

    sql = "INSERT INTO pets (nome, especie, tutor_id) VALUES (%s, %s, %s)"
    parametros = (pet.nome, pet.especie, id_tutor)
    resultado = executar_sql(sql, parametros, commit=True)
    novo_id = resultado["lastrowid"]

    return {
        "dados": {
            "id": novo_id,
            "nome": pet.nome,
            "especie": pet.especie,
            "tutor_id": id_tutor,
        },
        "didatica": {"sql": sql, "parametros": list(parametros)},
    }


@app.delete("/pets/{pet_id}")
def excluir_pet(pet_id: int = Path(gt=0)):
    sql = "DELETE FROM pets WHERE id = %s"
    parametros = (pet_id,)
    res = executar_sql(sql, parametros, commit=True)
    if res["rowcount"] == 0:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return {"dados": {"id": pet_id, "removido": True}}