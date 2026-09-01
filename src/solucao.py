import time
import random
from collections import defaultdict
import math

class Sector:
    def __init__(self, id, e, a, f):
        self.id = id
        self.e = e  # esplendor
        self.a = a  # agua normal
        self.f = f  # agua extra (caprichosa)

class ImperialGardenIG:
    def __init__(self, sectors, adj_list, palace_id, H, time_limit):
        self.sectors = sectors        # Dicionário de id -> Sector
        self.adj_list = adj_list      # Lista de adjacência
        self.palace_id = palace_id
        self.H = H
        self.time_limit = time_limit
        
        self.best_solution = set()
        self.best_splendor = 0

    def get_top2_f(self, current_solution):
        """Retorna a soma dos dois maiores f_i na solução atual."""
        f_values = [self.sectors[i].f for i in current_solution]
        f_values.sort(reverse=True)
        return sum(f_values[:2])

    def get_splendor(self, solution):
        return sum(self.sectors[i].e for i in solution)

    def is_valid_addition(self, current_solution, current_a_sum, current_top_fs, candidate_id):
        """Verifica em O(1) prático se a adição de um setor respeita o aqueduto."""
        candidate = self.sectors[candidate_id]
        new_a_sum = current_a_sum + candidate.a
        
        # Simula a entrada do novo f na lista dos dois maiores
        simulated_fs = current_top_fs + [candidate.f]
        simulated_fs.sort(reverse=True)
        new_f_sum = sum(simulated_fs[:2])
        
        return (new_a_sum + new_f_sum) <= self.H

    def greedy_construction(self, initial_solution, randomize=True):
        """Reconstrói a solução com aleatoriedade controlada (RCL) e Custo Efetivo."""
        solution = set(initial_solution)
        
        frontier = set()
        for u in solution:
            for v in self.adj_list[u]:
                if v not in solution:
                    frontier.add(v)
        
        current_a_sum = sum(self.sectors[i].a for i in solution)
        
        while frontier:
            f_values = [self.sectors[i].f for i in solution]
            f_values.sort(reverse=True)
            current_top_fs = f_values[:2] if f_values else [0]
            current_f_sum = sum(current_top_fs)
            
            candidates_list = []
            
            for candidate_id in frontier:
                if self.is_valid_addition(solution, current_a_sum, current_top_fs, candidate_id):
                    cand = self.sectors[candidate_id]
                    
                    # Calcula o delta do pior caso caprichoso
                    simulated_fs = current_top_fs + [cand.f]
                    simulated_fs.sort(reverse=True)
                    new_f_sum = sum(simulated_fs[:2])
                    delta_f = new_f_sum - current_f_sum
                    
                    # O Custo Efetivo é a água normal + o impacto no aqueduto extra
                    effective_cost = cand.a + delta_f
                    ratio = cand.e / (effective_cost + 1e-6) 
                    
                    candidates_list.append((ratio, candidate_id))
            
            if not candidates_list:
                break # Nenhum vizinho cabe
                
            # Ordena os candidatos do melhor para o pior custo-benefício
            candidates_list.sort(reverse=True, key=lambda x: x[0])
            
            # Restricted Candidate List (RCL): Escolhe aleatoriamente entre os Top 3
            # Isso quebra o determinismo e faz a meta-heurística explorar de verdade!
            if randomize:
                top_k = min(3, len(candidates_list)) # Pode testar variar esse K para 5
                chosen_candidate = random.choice(candidates_list[:top_k])[1]
            else:
                chosen_candidate = candidates_list[0][1]
            
            solution.add(chosen_candidate)
            current_a_sum += self.sectors[chosen_candidate].a
            frontier.remove(chosen_candidate)
            
            for v in self.adj_list[chosen_candidate]:
                if v not in solution:
                    frontier.add(v)
                    
        return solution

    def destruction(self, solution, num_cuts=2):
        """Destruição por Corte de Ramos (Garante mudança estrutural profunda)"""
        destroyed = set(solution)
        
        # Faz 1 a 3 cortes profundos no grafo
        for _ in range(num_cuts):
            if len(destroyed) <= 1:
                break
                
            # 1. Escolhe um vértice aleatório (que não o palácio) para ser a tesoura
            cut_node = random.choice(list(destroyed - {self.palace_id}))
            destroyed.remove(cut_node)
            
            # 2. BFS rápido a partir do palácio para salvar quem ainda tem conexão
            connected = {self.palace_id}
            queue = [self.palace_id]
            
            while queue:
                curr = queue.pop(0)
                for neighbor in self.adj_list[curr]:
                    if neighbor in destroyed and neighbor not in connected:
                        connected.add(neighbor)
                        queue.append(neighbor)
                        
            # 3. Tudo o que o BFS não alcançou foi "podado" automaticamente!
            destroyed = connected
            
        return destroyed

    def run(self):
        start_time = time.time()
        
        # Constrói a primeira solução sem aleatoriedade (Full Greedy)
        current_solution = self.greedy_construction({self.palace_id}, randomize=True)
        self.best_solution = set(current_solution)
        self.best_splendor = self.get_splendor(self.best_solution)
        current_splendor = self.best_splendor
        
        iterations = 0
        
        # Parâmetros de aceitação (Simulated Annealing simples)
        temperature = 2000.0
        cooling_rate = 0.995
        
        while time.time() - start_time < self.time_limit:
            iterations += 1
            
            # Destruição mais agressiva (beta entre 20% e 40%)
            partial_solution = self.destruction(current_solution, num_cuts=random.randint(1, 3))
            
            # Reconstrução randômica
            new_solution = self.greedy_construction(partial_solution, randomize=True)
            new_splendor = self.get_splendor(new_solution)
            
            # Critério de Aceitação
            if new_splendor >= current_splendor:
                # Aceita soluções melhores
                current_solution = new_solution
                current_splendor = new_splendor
                
                if new_splendor > self.best_splendor:
                    self.best_splendor = new_splendor
                    self.best_solution = set(new_solution)
            else:
                # Se for pior, aceita com uma probabilidade que diminui com o tempo
                # Isso permite dar "pulos" para fora de ótimos locais
                diff = current_splendor - new_splendor
                if random.random() < math.exp(-diff / temperature):
                    current_solution = new_solution
                    current_splendor = new_splendor
            
            # Esfria a temperatura
            temperature = max(1.0, temperature * cooling_rate)
                    
        print(f"Iterações realizadas: {iterations}")
        return self.best_solution, self.best_splendor

    
import sys

def parse_instance():
    """Lê a instância da entrada padrão de forma super rápida."""
    # Lê todo o arquivo e quebra nos espaços/quebras de linha
    input_data = sys.stdin.read().split()
    if not input_data:
        return None, None, None, None
        
    # Usamos um iterador para consumir os tokens sequencialmente
    iterator = iter(input_data)
    
    n = int(next(iterator))
    m = int(next(iterator))
    p = int(next(iterator))
    H = int(next(iterator))
    
    sectors = {}
    # Lendo os n setores (assumindo IDs de 1 a n sequencialmente)
    for i in range(1, n + 1):
        e = int(next(iterator))
        a = int(next(iterator))
        f = int(next(iterator))
        sectors[i] = Sector(i, e, a, f)
        
    adj_list = defaultdict(list)
    
    # Lendo as m conexões (portões)
    for _ in range(m):
        u = int(next(iterator))
        v = int(next(iterator))
        adj_list[u].append(v)
        adj_list[v].append(u) # O portão permite passagem nos dois sentidos
        
    return sectors, adj_list, p, H

if __name__ == "__main__":
    sectors, adj_list, palace_id, H = parse_instance()
    
    if sectors:
        # Coloque o tempo limite exigido pela especificação do trabalho (ex: 60s)
        time_limit = 240.0 
        print(f"Iniciando resolução para {len(sectors)} setores e H={H}...")
        
        ig = ImperialGardenIG(sectors, adj_list, palace_id, H, time_limit)
        best_C, best_val = ig.run()
        
        print(f"\nMelhor esplendor encontrado: {best_val}")
        print(f"Quantidade de setores cultivados: {len(best_C)}")
        # print(f"Setores: {sorted(list(best_C))}") # Descomente se quiser imprimir todos os IDs