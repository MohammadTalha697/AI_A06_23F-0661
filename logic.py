import random


class ResolutionEngine:
    def __init__(self):
        self.clauses = []
        self.steps = 0

    def reset(self):
        self.clauses = []
        self.steps = 0

    def neg(self, lit):
        if lit.startswith("~"):
            return lit[1:]
        return "~" + lit

    def tell(self, clause):
        key = tuple(sorted(clause))
        if key not in [tuple(sorted(c)) for c in self.clauses]:
            self.clauses.append(list(clause))

    def resolve(self, c1, c2):
        for lit in c1:
            comp = self.neg(lit)
            if comp in c2:
                resolvent = list(set(
                    [l for l in c1 if l != lit] +
                    [l for l in c2 if l != comp]
                ))
                # tautology check
                for l in resolvent:
                    if self.neg(l) in resolvent:
                        return None
                return resolvent
        return None

    def ask(self, query_lit):
        # Resolution Refutation: add ~query, try to derive empty clause
        self.steps += 1
        clauses = [list(c) for c in self.clauses]
        clauses.append([self.neg(query_lit)])

        max_iter = 300
        while max_iter > 0:
            max_iter -= 1
            new = []
            n = len(clauses)
            for i in range(n):
                for j in range(i + 1, n):
                    resolvent = self.resolve(clauses[i], clauses[j])
                    if resolvent is None:
                        continue
                    if len(resolvent) == 0:
                        return True  # contradiction found
                    key = tuple(sorted(resolvent))
                    if key not in [tuple(sorted(c)) for c in clauses] and \
                       key not in [tuple(sorted(c)) for c in new]:
                        new.append(resolvent)
            if not new:
                break
            clauses.extend(new)

        return False


class WumpusWorld:
    def __init__(self, size=4):
        self.size = size
        self.agent_pos = (0, 0)
        self.pits = []
        self.wumpus = None
        self.visited = set()
        self.safe = set()
        self.danger = set()
        self.inference_steps = 0
        self.kb = ResolutionEngine()
        self.game_over = False
        self.status_msg = ""

        self._generate_world()
        self._init_kb()

    def _generate_world(self):
        pit_count = max(1, self.size - 1)
        for _ in range(pit_count):
            for attempt in range(100):
                x = random.randint(0, self.size - 1)
                y = random.randint(0, self.size - 1)
                if (x, y) != (0, 0) and (x, y) not in self.pits:
                    self.pits.append((x, y))
                    break

        for attempt in range(100):
            x = random.randint(0, self.size - 1)
            y = random.randint(0, self.size - 1)
            if (x, y) != (0, 0) and (x, y) not in self.pits:
                self.wumpus = (x, y)
                break

    def _init_kb(self):
        # Start cell is safe
        self.kb.tell(["S_0_0"])
        self.safe.add((0, 0))
        self.visited.add((0, 0))
        self._encode_percepts(0, 0)

    def get_neighbors(self, x, y):
        result = []
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.size and 0 <= ny < self.size:
                result.append((nx, ny))
        return result

    def get_percepts(self, x, y):
        percepts = []
        for n in self.get_neighbors(x, y):
            if n in self.pits:
                percepts.append("Breeze")
            if n == self.wumpus:
                percepts.append("Stench")
        return list(set(percepts))

    def _encode_percepts(self, x, y):
        percepts = self.get_percepts(x, y)
        neighbors = self.get_neighbors(x, y)

        if "Breeze" not in percepts:
            for nx, ny in neighbors:
                self.kb.tell([f"~P_{nx}_{ny}"])
        else:
            clause = [f"P_{nx}_{ny}" for nx, ny in neighbors]
            self.kb.tell(clause)

        if "Stench" not in percepts:
            for nx, ny in neighbors:
                self.kb.tell([f"~W_{nx}_{ny}"])
        else:
            clause = [f"W_{nx}_{ny}" for nx, ny in neighbors]
            self.kb.tell(clause)

    def _run_inference(self):
        self.safe = set(self.visited)
        self.danger = set()

        for x in range(self.size):
            for y in range(self.size):
                if (x, y) in self.visited:
                    continue
                no_pit = self.kb.ask(f"~P_{x}_{y}")
                no_wump = self.kb.ask(f"~W_{x}_{y}")
                is_pit = self.kb.ask(f"P_{x}_{y}")
                is_wump = self.kb.ask(f"W_{x}_{y}")

                self.inference_steps = self.kb.steps

                if no_pit and no_wump:
                    self.safe.add((x, y))
                elif is_pit or is_wump:
                    self.danger.add((x, y))

    def update_kb(self):
        x, y = self.agent_pos
        self.visited.add((x, y))
        self.kb.tell([f"S_{x}_{y}"])
        self._encode_percepts(x, y)
        self._run_inference()
        return self.get_percepts(x, y)

    def move_agent(self, direction):
        if self.game_over:
            return []

        x, y = self.agent_pos
        if direction == "up":    x -= 1
        elif direction == "down": x += 1
        elif direction == "left": y -= 1
        elif direction == "right": y += 1

        if 0 <= x < self.size and 0 <= y < self.size:
            self.agent_pos = (x, y)

            if (x, y) in self.pits:
                self.game_over = True
                self.status_msg = "fell_in_pit"
            elif (x, y) == self.wumpus:
                self.game_over = True
                self.status_msg = "eaten_by_wumpus"

        return self.update_kb()