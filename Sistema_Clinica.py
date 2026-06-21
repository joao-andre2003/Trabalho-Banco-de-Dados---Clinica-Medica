from datetime import datetime
from tabulate import tabulate
import sys
import sqlite3

RUN_PROGRAM = True
DATABASE_FILE = "clinica_medica.db"

class Comand():
    def __init__(self, desc, func):
        self.desc = desc
        self.func = func

    def Execute(self):
        self.func()

    def __str__(self):
        return self.desc

original_input = input
def input(prompt=""):
    user_input = original_input(prompt)
    if user_input == r"/q":
        End_Program(forced_end=True)
    return user_input

    
def Execute_Query(query, params=(), commit=False):
    global DATABASE_FILE
    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()
    cursor.execute(query, params)

    if commit:
        conn.commit()
        result = cursor.rowcount
    else:
        result = cursor.fetchall()

    conn.close()

    if not commit and len(result) == 1:
        return result[0]
    return result

def Get_Input_That_Exists(table, columns_names): # Ver se o input existe na database
    validated = False
    while not validated:
        inputs = []
        conditions = " AND ".join([f"{col}=?" for col in columns_names])
        query = f"SELECT * FROM {table} WHERE {conditions}"

        for column_name in columns_names:
            user_input = input(f"{table} ({column_name}) > ")
            inputs.append(user_input)

        validated = Execute_Query(query, inputs)
        if not validated:
            print("Erro: Input nao encontrado na database")

    if len(inputs) == 1:
        return inputs[0]
    return inputs
        
def Get_Weekday(date):
    weekdays = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]
    day = datetime.strptime(date, "%Y-%m-%d").weekday()
    return weekdays[day]

def Get_Turno(horario):
    hour = datetime.strptime(horario, "%H:%M").hour
    minute = datetime.strptime(horario, "%H:%M").minute

    if hour >= 7 and hour <= 11: # 11 para a ultima consulta terminar 12 horas
        return "Manhã"
    elif hour >= 13 and hour <= 16 and minute == 30: # 16:30 para a consulta terminar 17:30 horas
        return "Tarde"
    else:
        return "None"

def Print_Tabulated_Result(result, headers):
    if not isinstance(result, list):
        result = [result]
    print(tabulate(result, headers=headers, tablefmt="grid"))

def End_Program(forced_end=False):
    if forced_end:
        sys.exit(0)

    global RUN_PROGRAM
    RUN_PROGRAM = False

def Agendar_Consulta():
    id_paciente, paciente = Get_Input_That_Exists("PACIENTE", ("id_paciente", "nome"))
    id_medico, medico = Get_Input_That_Exists("MEDICO", ("id_medico", "nome"))

    while True:
        try:
            sala = Get_Input_That_Exists("SALA", ("nome",))
            data = input("Insira a data para a consulta (YYYY-mm-dd ): ")
            horario = input("Insira o horario para a consulta (HH:MM): ")
            datetime.strptime(data, "%Y-%m-%d")
            datetime.strptime(horario, "%H:%M")

            turno = Get_Turno(horario)
            day = Get_Weekday(data)

            if day == "Sábado" or day == "Domingo":
                print("Clinica fechada no final de semana")
                continue

            consulta_query = (
                f"SELECT * FROM CONSULTA "
                f"WHERE data = '{data}' "
                f"AND horario = '{horario}' "
                f"AND id_sala = (SELECT id_sala FROM SALA WHERE nome = '{sala}') "
                f"AND id_status != (SELECT id_status FROM STATUS WHERE nome = 'Cancelada');"
            )

            if Execute_Query(consulta_query):
                print("Ha uma consulta marcada para esse dia e hora nessa sala! Escolha outra sala ou horario")
                continue

            disponibilidade_query = (
                f"SELECT * FROM DISPONIBILIDADE "
                f"WHERE turno = '{turno}' "
                f"AND id_medico = {id_medico} "
            )

            if not Execute_Query(disponibilidade_query):
                print("Medico sem disponibilidade nesse turno!")
                continue
            break
        except ValueError:
            print("Erro: Formato errado, tente novamente")

    descricao = input("Descricao da consulta > ")
    
    insert_query = (
        f"INSERT INTO CONSULTA (data, horario, descricao, id_medico, id_paciente, id_sala, id_status)"
        f"VALUES ('{data}', '{horario}', '{descricao}', {id_medico}, {id_paciente}, "
        f"(SELECT id_sala FROM SALA WHERE nome = '{sala}'), "
        f"(SELECT id_status FROM STATUS WHERE nome = 'Agendada'));"
    )
    Execute_Query(insert_query, commit=True)
    print("-~-~-~-~-~-~-~-~-~-~-~-~- AGENDAMENTO REALIZADO -~-~-~-~-~-~-~-~-~-~-~-~-")

def Listar_Consultas_do_Dia():
    result = None
    while True:
        try:
            data = input("Insira a data para listar as consultas (YYYY-mm-dd ): ")
            datetime.strptime(data, "%Y-%m-%d")

            listar_query = (
                f"SELECT" 
                f" C.horario,"
                f" P.nome,"
                f" M.nome,"
                f" S.nome,"
                f" ST.nome "
                f"FROM CONSULTA C "
                f"INNER JOIN PACIENTE P ON C.id_paciente = P.id_paciente "
                f"INNER JOIN MEDICO M   ON C.id_medico = M.id_medico "
                f"INNER JOIN SALA S     ON C.id_sala = S.id_sala "
                f"INNER JOIN STATUS ST  ON C.id_status = ST.id_status "
                f"WHERE C.data = '{data}'"
                f"ORDER BY C.horario ASC;"
            )
     
            result = Execute_Query(listar_query)
            break
        except ValueError:
            print(f"Erro: Formato errado, tente novamente")
            
    print(f"-~-~-~-~-~-~-~-~-~-~-~-~- CONSULTAS REGISTRADAS EM {data} -~-~-~-~-~-~-~-~-~-~-~-~-")
    headers = ["HORARIO" , "PACIENTE" , "MEDICO" , "SALA" , "STATUS"]
    Print_Tabulated_Result(result, headers)

def Consultar_Historico():
    cpf =  Get_Input_That_Exists("PACIENTE", ("cpf",))

    historico_query = (
        "SELECT " 
        " C.data, "
        " C.horario, "
        " M.nome, "
        " E.descricao, "
        " S.nome, "
        " ST.nome, "
        " C.descricao "
        "FROM CONSULTA C "
        "INNER JOIN PACIENTE P ON C.id_paciente = P.id_paciente "
        "INNER JOIN MEDICO M   ON C.id_medico = M.id_medico "
        "INNER JOIN SALA S     ON C.id_sala = S.id_sala "
        "INNER JOIN STATUS ST  ON C.id_status = ST.id_status "
        "INNER JOIN MEDICO_ESPECIALIDADE ME ON M.id_medico = ME.id_medico "
        "INNER JOIN ESPECIALIDADE E         ON ME.id_especialidade = E.id_especialidade "
        f"WHERE P.cpf = '{cpf}' "
        "GROUP BY C.id_consulta "
        "ORDER BY C.data DESC, C.horario DESC; "
    )

    result = Execute_Query(historico_query)
    print(f"-~-~-~-~-~-~-~-~-~-~-~-~- CONSULTAS REGISTRADAS PARA ESSE PACIENTE -~-~-~-~-~-~-~-~-~-~-~-~-")
    headers = ["DATA" , "HORARIO" , "MEDICO" , "ESPECIALIDADE" , "SALA" , "STATUS", "DESCRICAO"]
    Print_Tabulated_Result(result, headers)

def Alterar_Status():
    print(f"Selecione o id das seguintes consultas que podem ser alteradas: ")

    listar_query = (
        "SELECT" 
        " C.id_consulta,"
        " C.data,"
        " C.horario,"
        " P.nome,"
        " M.nome,"
        " S.nome,"
        " ST.nome "
        "FROM CONSULTA C "
        "INNER JOIN PACIENTE P ON C.id_paciente = P.id_paciente "
        "INNER JOIN MEDICO M   ON C.id_medico = M.id_medico "
        "INNER JOIN SALA S     ON C.id_sala = S.id_sala "
        "INNER JOIN STATUS ST  ON C.id_status = ST.id_status "
        "WHERE C.id_status != (SELECT id_status FROM STATUS WHERE nome = 'Realizada')"
        "ORDER BY C.id_consulta ASC;"
    )

    result_listar = Execute_Query(listar_query)
    headers = ["ID" , "DATA" , "HORARIO" , "PACIENTE" , "MEDICO" , "SALA" , "STATUS"]
    Print_Tabulated_Result(result_listar, headers)

    while True:
        id_consulta = Get_Input_That_Exists("CONSULTA", ("id_consulta",))
        status_nome = Get_Input_That_Exists("STATUS", ("nome",))

        alter_status_query = (
            "UPDATE CONSULTA "
            f"SET id_status = (SELECT id_status FROM STATUS WHERE nome = '{status_nome}') "
            f"WHERE id_consulta = {id_consulta} "
            f"AND id_status != (SELECT id_status FROM STATUS WHERE nome = 'Realizada');"
        )

        result = Execute_Query(alter_status_query, commit=True)
        if not result:
            print("Erro: Input invalido")
            continue
        break
    print(f"-~-~-~-~-~-~-~-~-~-~-~-~- STATUS DA CONSULTA ALTERADO -~-~-~-~-~-~-~-~-~-~-~-~-")

def Atendimentos_do_Profissional():
    query_get_ids = (
        "SELECT id_medico FROM MEDICO;"
    )

    ids_str = Execute_Query(query_get_ids)

    print(f"-~-~-~-~-~-~-~-~-~-~-~-~- RELATORIOS DOS MEDICOS -~-~-~-~-~-~-~-~-~-~-~-~-")
    for id in ids_str:
        id = id[0]
        query_relatorio = (
            "SELECT"
            " M.nome,"
            " COUNT(C.id_consulta),"
            " COUNT(CASE WHEN ST.nome = 'Realizada' THEN 1 END),"
            " COUNT(CASE WHEN ST.nome = 'Cancelada' THEN 1 END),"
            " COUNT(CASE WHEN ST.nome = 'Falta' THEN 1 END) "
            "FROM MEDICO M "
            "INNER JOIN CONSULTA C ON M.id_medico = C.id_medico "
            "INNER JOIN STATUS ST  ON C.id_status = ST.id_status "
            f"WHERE M.id_medico = {int(id)} "
            "GROUP BY M.id_medico; "
        )

        medico, c_total, c_realizadas, c_canceladas, c_faltas = Execute_Query(query_relatorio)
        print(f"> Nome: {medico}")
        print(f"> Total Consultas: {c_total}")
        print(f"   > Consultas Realizadas: {c_realizadas}")
        print(f"   > Consultas Canceladas: {c_canceladas}")
        print(f"   > Consultas Faltadas: {c_faltas}")
        print("-" * 30)

def main():
    comands = [
        Comand("Sair", End_Program),
        Comand("Agendar nova consulta", Agendar_Consulta),
        Comand("Listar consultas do dia", Listar_Consultas_do_Dia),
        Comand("Consultar historico de um paciente", Consultar_Historico),
        Comand("Alterar status de uma consulta", Alterar_Status),
        Comand("Relatório de atendimentos por profissional", Atendimentos_do_Profissional)
    ]

    while(RUN_PROGRAM):
        print("========================= Sistema Clinica Medica =========================")
        print(".Digite /q para cancelar operacao e encerrar programa")
        for i, comand in enumerate(comands):
            print(f"{i}. {comand}")
        
        try:
            user_input = input("> ")
            print("")
            comands[int(user_input)].Execute()
            input("\nContinuar...\n")
        except (ValueError, IndexError):
            print("Erro: Insira um input valido.")
    input("========================= PROGRAMA ENCERRADO =========================")
main()