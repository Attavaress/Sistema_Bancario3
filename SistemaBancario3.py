import textwrap
from abc import ABC, abstractmethod
from datetime import datetime

# --- CLASSES DE DOMÍNIO ---

class Cliente:
    # Classe base para um cliente do banco.
    # Gerencia as contas do cliente e realiza transações.
    def __init__(self, endereco):
        self.endereco = endereco
        self.contas = []

    def realizar_transacao(self, conta, transacao):
        # Inicia uma transação na conta especificada.
        # A validação da transação (limites, etc) é feita no método registrar.
        if len(conta.historico.transacoes_do_dia()) >= 10:
            print("\n@@@ Você excedeu o número de transações permitidas para hoje! @@@")
            return
        transacao.registrar(conta)

    def adicionar_conta(self, conta):
        # Adiciona uma nova conta à lista de contas do cliente.
        self.contas.append(conta)

class PessoaFisica(Cliente):
    # Representa um cliente do tipo Pessoa Física.
    # Herda de Cliente e adiciona atributos específicos como nome, data de nascimento e CPF.
    def __init__(self, nome, data_nascimento, cpf, endereco):
        super().__init__(endereco)
        self.nome = nome
        self.data_nascimento = data_nascimento
        self.cpf = cpf

class Conta:
    # Classe base para uma conta bancária.
    # Contém os dados essenciais de uma conta e os métodos para operações básicas.
    def __init__(self, numero, cliente):
        self._saldo = 0
        self._numero = numero
        self._agencia = "0001"
        self._cliente = cliente
        self._historico = Historico()

    @classmethod
    def nova_conta(cls, cliente, numero):
        # Método de fábrica para criar uma nova conta.
        return cls(numero, cliente)

    @property
    def saldo(self):
        return self._saldo

    @property
    def numero(self):
        return self._numero

    @property
    def agencia(self):
        return self._agencia

    @property
    def cliente(self):
        return self._cliente

    @property
    def historico(self):
        return self._historico

    def sacar(self, valor):
        # Realiza um saque na conta.
        # Retorna True se bem-sucedido, False caso contrário.
        saldo_insuficiente = valor > self.saldo
        
        if saldo_insuficiente:
            print("\n@@@ Operação falhou! Você não tem saldo suficiente. @@@")
            return False
        
        if valor > 0:
            self._saldo -= valor
            print("\n=== Saque realizado com sucesso! ===")
            return True
        
        print("\n@@@ Operação falhou! O valor informado é inválido. @@@")
        return False

    def depositar(self, valor):
        # Realiza um depósito na conta.
        # Retorna True se bem-sucedido, False caso contrário.
        if valor > 0:
            self._saldo += valor
            print("\n=== Depósito realizado com sucesso! ===")
            return True
        
        print("\n@@@ Operação falhou! O valor informado é inválido. @@@")
        return False

class ContaCorrente(Conta):
    # Representa uma Conta Corrente, que é um tipo de Conta.
    # Adiciona regras de limite de valor por saque e quantidade de saques.
    def __init__(self, numero, cliente, limite=500, limite_saques=3):
        super().__init__(numero, cliente)
        self.limite = limite
        self.limite_saques = limite_saques

    def sacar(self, valor):
        # Sobrescreve o método sacar para incluir as regras da conta corrente.
        
        # CORREÇÃO: Filtra apenas os saques realizados no dia de hoje.
        saques_hoje = [
            transacao for transacao in self.historico.transacoes_do_dia()
            if transacao["tipo"] == Saque.__name__
        ]
        
        excedeu_limite_valor = valor > self.limite
        excedeu_limite_saques = len(saques_hoje) >= self.limite_saques

        if excedeu_limite_valor:
            print(f"\n@@@ Operação falhou! O valor do saque excede o limite de R$ {self.limite:.2f}. @@@")
            return False
        
        if excedeu_limite_saques:
            print(f"\n@@@ Operação falhou! Número máximo de {self.limite_saques} saques excedido. @@@")
            return False
        
        # Se passou nas validações, chama o método sacar da classe pai (Conta)
        return super().sacar(valor)

    def __str__(self):
        return f"""\
            Agência:\t{self.agencia}
            C/C:\t\t{self.numero}
            Titular:\t{self.cliente.nome}
        """

class Historico:
    # Armazena o histórico de transações de uma conta.
    def __init__(self):
        self._transacoes = []

    @property
    def transacoes(self):
        return self._transacoes

    def adicionar_transacao(self, transacao):
        # Armazena a transação como um dicionário para o extrato
        self._transacoes.append(
            {
                "tipo": transacao.__class__.__name__,
                "valor": transacao.valor,
                "data": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            }
        )
    
    def transacoes_do_dia(self):
        # Retorna as transações realizadas no dia atual.
        data_hoje = datetime.utcnow().date()
        transacoes_diarias = []
        for transacao in self.transacoes:
            data_transacao = datetime.strptime(transacao["data"], "%d-%m-%Y %H:%M:%S").date()
            if data_hoje == data_transacao:
                transacoes_diarias.append(transacao)
        return transacoes_diarias

class Transacao(ABC):
    # Classe abstrata para representar uma Transação.
    # Define a interface que todas as transações (Saque, Deposito) devem seguir.
    @property
    @abstractmethod
    def valor(self):
        pass

    @abstractmethod
    def registrar(self, conta):
        pass

class Saque(Transacao):
    # Representa a transação de Saque.
    def __init__(self, valor):
        self._valor = valor

    @property
    def valor(self):
        return self._valor

    def registrar(self, conta):
        # Executa a operação de saque na conta e, se bem-sucedida,
        # adiciona a transação ao histórico.
        sucesso_transacao = conta.sacar(self.valor)

        if sucesso_transacao:
            conta.historico.adicionar_transacao(self)

class Deposito(Transacao):
    # Representa a transação de Depósito.
    def __init__(self, valor):
        self._valor = valor

    @property
    def valor(self):
        return self._valor

    def registrar(self, conta):
        # Executa a operação de depósito na conta e, se bem-sucedida,
        # adiciona a transação ao histórico.
        sucesso_transacao = conta.depositar(self.valor)

        if sucesso_transacao:
            conta.historico.adicionar_transacao(self)


# --- FUNÇÕES AUXILIARES E LÓGICA PRINCIPAL ---

def menu():
    menu_text = """\n
    ================ MENU ================
    [d]\tDepositar
    [s]\tSacar
    [e]\tExtrato
    [nc]\tNova conta
    [lc]\tListar contas
    [nu]\tNovo usuário
    [q]\tSair
    => """
    return input(textwrap.dedent(menu_text))

def filtrar_cliente(cpf, clientes):
    # Busca um cliente na lista pelo CPF.
    clientes_filtrados = [cliente for cliente in clientes if cliente.cpf == cpf]
    return clientes_filtrados[0] if clientes_filtrados else None

def recuperar_conta_cliente(cliente):
    # ATUALIZAÇÃO: Permite que o usuário escolha uma conta se tiver mais de uma.
    if not cliente.contas:
        print("\n@@@ Cliente não possui conta! @@@")
        return None

    # Se houver apenas uma conta, retorna ela diretamente.
    if len(cliente.contas) == 1:
        return cliente.contas[0]

    # Se houver múltiplas contas, permite ao usuário escolher.
    print("\nContas encontradas para este cliente:")
    for i, conta in enumerate(cliente.contas, start=1):
        print(f"  [{i}] - Agência: {conta.agencia}, C/C: {conta.numero}")
    
    while True:
        try:
            escolha = int(input("Escolha o número da conta que deseja operar: "))
            if 1 <= escolha <= len(cliente.contas):
                return cliente.contas[escolha - 1]
            else:
                print("\n@@@ Opção inválida. Por favor, escolha um número da lista. @@@")
        except ValueError:
            print("\n@@@ Entrada inválida. Por favor, digite apenas o número da conta. @@@")


def depositar(clientes):
    cpf = input("Informe o CPF do cliente: ")
    cliente = filtrar_cliente(cpf, clientes)

    if not cliente:
        print("\n@@@ Cliente não encontrado! @@@")
        return

    valor = float(input("Informe o valor do depósito: "))
    transacao = Deposito(valor)

    conta = recuperar_conta_cliente(cliente)
    if not conta:
        return

    cliente.realizar_transacao(conta, transacao)

def sacar(clientes):
    cpf = input("Informe o CPF do cliente: ")
    cliente = filtrar_cliente(cpf, clientes)

    if not cliente:
        print("\n@@@ Cliente não encontrado! @@@")
        return

    valor = float(input("Informe o valor do saque: "))
    transacao = Saque(valor)

    conta = recuperar_conta_cliente(cliente)
    if not conta:
        return

    cliente.realizar_transacao(conta, transacao)

def exibir_extrato(clientes):
    cpf = input("Informe o CPF do cliente: ")
    cliente = filtrar_cliente(cpf, clientes)

    if not cliente:
        print("\n@@@ Cliente não encontrado! @@@")
        return

    conta = recuperar_conta_cliente(cliente)
    if not conta:
        return

    print("\n================ EXTRATO ================")
    transacoes = conta.historico.transacoes

    extrato = ""
    if not transacoes:
        extrato = "Não foram realizadas movimentações."
    else:
        for transacao in transacoes:
            extrato += f"\n{transacao['data']} - {transacao['tipo']}:\n\tR$ {transacao['valor']:.2f}"

    print(extrato)
    print(f"\nSaldo:\n\tR$ {conta.saldo:.2f}")
    print("==========================================")

def criar_cliente(clientes):
    cpf = input("Informe o CPF (somente número): ")
    cliente = filtrar_cliente(cpf, clientes)

    if cliente:
        print("\n@@@ Já existe cliente com esse CPF! @@@")
        return

    nome = input("Informe o nome completo: ")
    data_nascimento = input("Informe a data de nascimento (dd-mm-aaaa): ")
    endereco = input("Informe o endereço (logradouro, nro - bairro - cidade/sigla estado): ")

    cliente = PessoaFisica(nome=nome, data_nascimento=data_nascimento, cpf=cpf, endereco=endereco)
    clientes.append(cliente)

    print("\n=== Cliente criado com sucesso! ===")

def criar_conta(numero_conta, clientes, contas):
    cpf = input("Informe o CPF do cliente: ")
    cliente = filtrar_cliente(cpf, clientes)

    if not cliente:
        print("\n@@@ Cliente não encontrado, fluxo de criação de conta encerrado! @@@")
        return

    conta = ContaCorrente.nova_conta(cliente=cliente, numero=numero_conta)
    contas.append(conta)
    cliente.adicionar_conta(conta)

    print("\n=== Conta criada com sucesso! ===")

def listar_contas(contas):
    for conta in contas:
        print("=" * 100)
        print(textwrap.dedent(str(conta)))

def main():
    clientes = []
    contas = []

    while True:
        opcao = menu()

        if opcao == "d":
            depositar(clientes)
        elif opcao == "s":
            sacar(clientes)
        elif opcao == "e":
            exibir_extrato(clientes)
        elif opcao == "nu":
            criar_cliente(clientes)
        elif opcao == "nc":
            numero_conta = len(contas) + 1
            criar_conta(numero_conta, clientes, contas)
        elif opcao == "lc":
            listar_contas(contas)
        elif opcao == "q":
            print("\nObrigado por utilizar nossos serviços! Até breve!\n")
            break
        else:
            print("\n@@@ Operação inválida, por favor selecione novamente a operação desejada. @@@")

if __name__ == "__main__":
    main()