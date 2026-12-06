ximport pygame
import sys, math, random, time
from collections import defaultdict

# ──────────────────────────────────────────────────────
#  WINDOW & LAYOUT
# ──────────────────────────────────────────────────────
WIN_W, WIN_H = 1340, 820
BOARD_PX     = 560
CELL         = BOARD_PX // 8
BX           = 350          # board left
BY           = 130          # board top
FPS          = 60

# ──────────────────────────────────────────────────────
#  COLOURS
# ──────────────────────────────────────────────────────
BG         = ( 10,  10,  15)
PANEL      = ( 16,  16,  24)
SURF2      = ( 26,  26,  38)
SURF3      = ( 34,  34,  52)
GOLD       = (232, 197,  71)
GOLD_D     = (160, 135,  45)
GOLD_L     = (255, 225, 110)
RED_C      = (220,  60,  60)
RED_D      = (160,  35,  35)
RED_L      = (255, 110, 110)
GREEN_C    = ( 60, 200,  90)
GREEN_D    = ( 30, 130,  60)
ORANGE_C   = (220, 140,  40)
LIGHT_SQ   = (200, 158,  90)
DARK_SQ    = (110,  65,  35)
WHITE      = (240, 237, 230)
MUTED      = (120, 120, 148)
FAINT      = ( 50,  50,  70)

# ──────────────────────────────────────────────────────
#  PIECE CONSTANTS
# ──────────────────────────────────────────────────────
EMPTY  = 0
RED_P  = 1
BLK_P  = 2
RED_K  = 3
BLK_K  = 4

# ══════════════════════════════════════════════════════
#  BOARD  (pure logic, no pygame)
# ══════════════════════════════════════════════════════
class Board:
    def __init__(self):
        self.grid = [[EMPTY]*8 for _ in range(8)]
        self._setup()

    def _setup(self):
        for r in range(3):
            for c in range(8):
                if (r+c)%2 == 1: self.grid[r][c] = BLK_P
        for r in range(5,8):
            for c in range(8):
                if (r+c)%2 == 1: self.grid[r][c] = RED_P

    def copy(self):
        b = Board.__new__(Board)
        b.grid = [row[:] for row in self.grid]
        return b

    def get(self, r, c):    return self.grid[r][c]
    def is_empty(self,r,c): return 0<=r<8 and 0<=c<8 and self.grid[r][c]==EMPTY
    def is_opp(self,r,c,player):
        p = self.grid[r][c]
        return p in (BLK_P,BLK_K) if player==RED_P else p in (RED_P,RED_K)

    def pieces(self, player):
        out=[]
        for r in range(8):
            for c in range(8):
                p=self.grid[r][c]
                if player==RED_P and p in (RED_P,RED_K): out.append((r,c))
                if player==BLK_P and p in (BLK_P,BLK_K): out.append((r,c))
        return out

    def count(self, player): return len(self.pieces(player))

    def _dirs(self,r,c):
        p=self.grid[r][c]
        if p in (RED_K,BLK_K): return [(-1,-1),(-1,1),(1,-1),(1,1)]
        if p==RED_P:            return [(-1,-1),(-1,1)]
        return [(1,-1),(1,1)]

    def _piece_moves(self,r,c):
        out=[]
        for dr,dc in self._dirs(r,c):
            if self.is_empty(r+dr,c+dc):
                out.append(Move(r,c,r+dr,c+dc,[]))
        return out

    def _piece_jumps(self,r,c,visited=None):
        if visited is None: visited=set()
        player = RED_P if self.grid[r][c] in (RED_P,RED_K) else BLK_P
        out=[]
        for dr,dc in self._dirs(r,c):
            mr,mc = r+dr, c+dc
            lr,lc = r+dr*2, c+dc*2
            key=(mr,mc)
            if (0<=lr<8 and 0<=lc<8
                and self.is_opp(mr,mc,player)
                and self.is_empty(lr,lc)
                and key not in visited):
                nb=self._sim_jump(r,c,mr,mc,lr,lc)
                further=nb._piece_jumps(lr,lc,visited|{key})
                if not further:
                    out.append(Move(r,c,lr,lc,[(mr,mc)]))
                else:
                    for j in further:
                        out.append(Move(r,c,j.to_r,j.to_c,[(mr,mc)]+j.jumped))
        return out

    def _sim_jump(self,fr,fc,mr,mc,lr,lc):
        nb=self.copy()
        piece=nb.grid[fr][fc]
        nb.grid[lr][lc]=piece
        nb.grid[fr][fc]=EMPTY
        nb.grid[mr][mc]=EMPTY
        if piece==RED_P and lr==0: nb.grid[lr][lc]=RED_K
        if piece==BLK_P and lr==7: nb.grid[lr][lc]=BLK_K
        return nb

    # CSP mandatory-jump constraint
    def valid_moves(self, player):
        jumps, moves = [], []
        for r,c in self.pieces(player):
            jumps += self._piece_jumps(r,c)
            moves += self._piece_moves(r,c)
        return jumps if jumps else moves

    def valid_moves_for(self,r,c):
        player = RED_P if self.grid[r][c] in (RED_P,RED_K) else BLK_P
        all_m  = self.valid_moves(player)
        has_j  = any(m.is_jump for m in all_m)
        result = [m for m in all_m if m.from_r==r and m.from_c==c]
        if has_j: result=[m for m in result if m.is_jump]
        return result

    def apply(self, move):
        nb=self.copy()
        piece=nb.grid[move.from_r][move.from_c]
        nb.grid[move.to_r][move.to_c]=piece
        nb.grid[move.from_r][move.from_c]=EMPTY
        for jr,jc in move.jumped: nb.grid[jr][jc]=EMPTY
        if piece==RED_P and move.to_r==0: nb.grid[move.to_r][move.to_c]=RED_K
        if piece==BLK_P and move.to_r==7: nb.grid[move.to_r][move.to_c]=BLK_K
        return nb

    def state_key(self):
        return tuple(tuple(r) for r in self.grid)

    def has_only_kings(self, player):
        pcs=self.pieces(player)
        return bool(pcs) and all(self.grid[r][c] in (RED_K,BLK_K) for r,c in pcs)


class Move:
    def __init__(self,fr,fc,tr,tc,jumped):
        self.from_r,self.from_c=fr,fc
        self.to_r,self.to_c=tr,tc
        self.jumped=jumped
        self.is_jump=len(jumped)>0

    def notation(self):
        f='abcdefgh'
        s=f"{f[self.from_c]}{8-self.from_r}\u2192{f[self.to_c]}{8-self.to_r}"
        if self.jumped: s+=f" x{len(self.jumped)}"
        return s

# ══════════════════════════════════════════════════════
#  DRAW / INFINITE-LOOP DETECTION
# ══════════════════════════════════════════════════════
class DrawDetector:
    MAX_NO_CAPTURE = 40

    def __init__(self):
        self.pos_count  = defaultdict(int)
        self.no_cap_ctr = 0

    def reset(self):
        self.pos_count.clear()
        self.no_cap_ctr = 0

    def record(self, board, move):
        """Call AFTER applying move. Returns draw reason string or None."""
        if move.is_jump:
            self.no_cap_ctr = 0
        else:
            self.no_cap_ctr += 1

        if self.no_cap_ctr >= self.MAX_NO_CAPTURE:
            return f"Draw - {self.MAX_NO_CAPTURE}-move no-capture rule"

        key = board.state_key()
        self.pos_count[key] += 1
        if self.pos_count[key] >= 3:
            return "Draw - 3-fold position repetition"

        total = board.count(RED_P) + board.count(BLK_P)
        if (total <= 4
                and board.has_only_kings(RED_P)
                and board.has_only_kings(BLK_P)
                and self.no_cap_ctr >= 20):
            return "Draw - King fortress (no progress)"

        return None


# ══════════════════════════════════════════════════════
#  HEURISTIC  EVALUATION
# ══════════════════════════════════════════════════════
_CB = [
    [0,0,0,0,0,0,0,0],
    [0,1,1,1,1,1,1,0],
    [0,1,2,2,2,2,1,0],
    [0,1,2,3,3,2,1,0],
    [0,1,2,3,3,2,1,0],
    [0,1,2,2,2,2,1,0],
    [0,1,1,1,1,1,1,0],
    [0,0,0,0,0,0,0,0],
]

def evaluate(board, player):
    score = 0.0
    for r in range(8):
        for c in range(8):
            p  = board.grid[r][c]
            cb = _CB[r][c] * 0.08
            if   p == RED_P: score += 1.0 + cb + (7-r)*0.04
            elif p == RED_K: score += 2.7 + cb
            elif p == BLK_P: score -= 1.0 + cb +    r *0.04
            elif p == BLK_K: score -= 2.7 + cb
    rm = len(board.valid_moves(RED_P))
    bm = len(board.valid_moves(BLK_P))
    score += (rm-bm)*0.12
    return score if player==RED_P else -score


# ══════════════════════════════════════════════════════
#  MINIMAX  +  ALPHA-BETA  PRUNING
# ══════════════════════════════════════════════════════
class MinimaxAI:
    def __init__(self, player, depth=4):
        self.player   = player
        self.opp      = BLK_P if player==RED_P else RED_P
        self.depth    = depth
        self.nodes    = 0
        self.last_eval= 0.0

    def best_move(self, board):
        self.nodes = 0
        moves = board.valid_moves(self.player)
        if not moves: return None
        best, bval = None, -math.inf
        for m in moves:
            v = self._ab(board.apply(m), self.depth-1, -math.inf, math.inf, False)
            if v > bval: bval, best = v, m
        self.last_eval = bval
        return best

    def _ab(self, board, depth, alpha, beta, maxi):
        self.nodes += 1
        pl    = self.player if maxi else self.opp
        moves = board.valid_moves(pl)
        if depth==0 or not moves:
            if not moves: return -900 if maxi else 900
            return evaluate(board, self.player)
        if maxi:
            v = -math.inf
            for m in moves:
                v = max(v, self._ab(board.apply(m), depth-1, alpha, beta, False))
                alpha = max(alpha, v)
                if beta <= alpha: break
            return v
        else:
            v = math.inf
            for m in moves:
                v = min(v, self._ab(board.apply(m), depth-1, alpha, beta, True))
                beta = min(beta, v)
                if beta <= alpha: break
            return v


# ══════════════════════════════════════════════════════
#  Q-LEARNING  AGENT
# ══════════════════════════════════════════════════════
class QLAgent:
    ALPHA=0.30; GAMMA=0.90; EPS_MIN=0.05

    def __init__(self, player):
        self.player  = player
        self.opp     = BLK_P if player==RED_P else RED_P
        self.qtable  = defaultdict(float)
        self.epsilon = 1.0
        self.episodes= 0
        self.wins    = 0
        self.losses  = 0

    def _key(self, board, move):
        return (board.state_key(),(move.from_r,move.from_c,move.to_r,move.to_c))

    def _maxq(self, board, moves):
        if not moves: return 0.0
        return max(self.qtable[self._key(board,m)] for m in moves)

    def choose(self, board, greedy=False):
        moves = board.valid_moves(self.player)
        if not moves: return None
        if not greedy and random.random()<self.epsilon:
            return random.choice(moves)
        return max(moves, key=lambda m: self.qtable[self._key(board,m)])

    def _upd(self, board, move, reward, nb):
        nm  = nb.valid_moves(self.opp)
        mxf = self._maxq(nb,nm)
        k   = self._key(board,move)
        self.qtable[k] += self.ALPHA*(reward+self.GAMMA*mxf-self.qtable[k])

    def train_episode(self):
        board = Board(); turn=RED_P; steps=0
        ls=None; lm=None
        while steps<200:
            moves=board.valid_moves(turn)
            if not moves:
                winner=BLK_P if turn==RED_P else RED_P
                if self.player==winner: self.wins+=1
                else:                  self.losses+=1
                if ls and lm:
                    k=self._key(ls,lm)
                    self.qtable[k]+=self.ALPHA*(5.0 if self.player==winner else -5.0)
                break
            if turn==self.player:
                move=self.choose(board)
                pc=board.count(BLK_P if self.player==RED_P else RED_P)
                nb=board.apply(move)
                nc=nb.count(BLK_P if self.player==RED_P else RED_P)
                rew=float(pc-nc)
                if nb.grid[move.to_r][move.to_c] in (RED_K,BLK_K) and \
                   board.grid[move.from_r][move.from_c] not in (RED_K,BLK_K): rew+=0.5
                if ls: self._upd(ls,lm,0,board)
                ls,lm=board,move
                self._upd(board,move,rew,nb)
                board=nb
            else:
                mv2=random.choice(moves); board=board.apply(mv2)
            turn=BLK_P if turn==RED_P else RED_P; steps+=1
        self.episodes+=1
        self.epsilon=max(self.EPS_MIN,self.epsilon*0.998)

    @property
    def win_rate(self):
        t=self.wins+self.losses; return self.wins/t if t else 0.0
    @property
    def q_states(self): return len(self.qtable)


# ══════════════════════════════════════════════════════
#  TUTORIAL DATA
# ══════════════════════════════════════════════════════
TUTORIAL_PAGES = [
    {
        "title": "Welcome to Checkers AI",
        "lines": [
            "A classic 2-player strategy game on an 8x8",
            "board.  RED vs GOLD — RED always moves first.",
            "",
            "Goal: capture ALL opponent pieces, or block",
            "them so they cannot move at all.",
        ],
        "scene": "start",
    },
    {
        "title": "Basic Movement",
        "lines": [
            "Regular pieces move ONE square diagonally",
            "FORWARD only — onto dark squares only.",
            "",
            "Click a piece to see valid moves (green dots).",
            "Click a green dot to move there.",
        ],
        "scene": "move",
    },
    {
        "title": "Capturing (Mandatory!)",
        "lines": [
            "Jump diagonally OVER an opponent to capture.",
            "Captured piece is removed from the board.",
            "",
            "WARNING: If a jump is available, you MUST",
            "take it. You cannot skip a capture!",
        ],
        "scene": "capture",
    },
    {
        "title": "Multi-Jump Chains",
        "lines": [
            "After capturing, if the same piece can jump",
            "again — it MUST continue jumping.",
            "",
            "Chain multiple captures in one turn to",
            "devastate your opponent's army!",
        ],
        "scene": "chain",
    },
    {
        "title": "Becoming a King",
        "lines": [
            "Reach the opponent's BACK ROW to promote.",
            "A crown marks your king piece.",
            "",
            "Kings move AND capture in ALL FOUR diagonal",
            "directions — forward AND backward!",
        ],
        "scene": "king",
    },
    {
        "title": "Draw Rules — No Infinite Loops!",
        "lines": [
            "The game ends in a DRAW if:",
            "  * Same position repeats 3 times",
            "  * 40 moves pass without a capture",
            "  * King fortress with no progress",
            "",
            "This prevents kings chasing each other!",
        ],
        "scene": "draw",
    },
    {
        "title": "AI Algorithms",
        "lines": [
            "MINIMAX + ALPHA-BETA:",
            "  Searches game tree 2-6 levels deep,",
            "  pruning branches that cannot affect result.",
            "",
            "Q-LEARNING: RL agent trains by self-play,",
            "  building state-action value table.",
        ],
        "scene": "algo",
    },
    {
        "title": "Controls",
        "lines": [
            "START/PAUSE/END — toolbar buttons (click!)",
            "SPACE — toggle pause",
            "F1=HvBot  F2=Q-Learning  F5=BvB",
            "F4=Difficulty  F3=Tutorial",
            "N=New game  U=Undo  ESC=Quit",
        ],
        "scene": "controls",
    },
]

def _scene_data(scene):
    R,B,RK,BK = RED_P,BLK_P,RED_K,BLK_K
    scenes = {
        "start": {
            "pieces": [(0,1,B),(0,3,B),(0,5,B),(0,7,B),
                       (1,0,B),(1,2,B),(1,4,B),(1,6,B),
                       (2,1,B),(2,3,B),(2,5,B),(2,7,B),
                       (5,0,R),(5,2,R),(5,4,R),(5,6,R),
                       (6,1,R),(6,3,R),(6,5,R),(6,7,R),
                       (7,0,R),(7,2,R),(7,4,R),(7,6,R)],
            "dots":[], "arrows":[]
        },
        "move": {
            "pieces":[(5,2,R)],
            "dots":[(4,1),(4,3)],
            "arrows":[(5,2,4,1)]
        },
        "capture": {
            "pieces":[(5,2,R),(4,3,B)],
            "dots":[(3,4)],
            "arrows":[(5,2,3,4)]
        },
        "chain": {
            "pieces":[(6,1,R),(5,2,B),(3,4,B)],
            "dots":[(4,3),(2,5)],
            "arrows":[(6,1,4,3),(4,3,2,5)]
        },
        "king": {
            "pieces":[(1,2,R),(0,3,RK)],
            "dots":[],
            "arrows":[(1,2,0,3)]
        },
        "draw": {
            "pieces":[(1,0,RK),(6,7,BK)],
            "dots":[],
            "arrows":[(1,0,2,1),(6,7,5,6),(2,1,3,2),(5,6,4,5)]
        },
        "algo": {
            "pieces":[(3,2,R),(3,4,R),(4,3,B),(4,5,B)],
            "dots":[(2,3),(2,5)],
            "arrows":[]
        },
        "controls": {
            "pieces":[(4,3,RK),(3,2,BK),(5,4,B)],
            "dots":[],
            "arrows":[]
        },
    }
    return scenes.get(scene, scenes["start"])


# ══════════════════════════════════════════════════════
#  MAIN GAME CLASS
# ══════════════════════════════════════════════════════
class CheckersGame:

    DIFFS  = ["Easy","Medium","Hard"]
    DDEPTH = {"Easy":2,"Medium":4,"Hard":6}
    DDESC  = {
        "Easy":  "Depth 2  40% random  Weakened eval",
        "Medium":"Depth 4  Alpha-Beta  Balanced eval",
        "Hard":  "Depth 6  Full a-b    Advanced pos.",
    }

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Checkers AI  v2.0")
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        self.clock  = pygame.time.Clock()
        self._init_fonts()
        self.scores   = {RED_P:0, BLK_P:0}
        self.diff_idx = 1
        self.mode     = "hvb"
        self.tut_open = False
        self.tut_page = 0
        self.tut_anim = 0
        self._new_game(keep_scores=False)

    def _init_fonts(self):
        self.fXL = pygame.font.SysFont("monospace", 28, bold=True)
        self.fLG = pygame.font.SysFont("monospace", 19, bold=True)
        self.fMD = pygame.font.SysFont("monospace", 14)
        self.fSM = pygame.font.SysFont("monospace", 12)
        self.fXS = pygame.font.SysFont("monospace", 10)

    # ──────────────────────────────────────────────
    #  GAME STATE
    # ──────────────────────────────────────────────
    def _new_game(self, keep_scores=True):
        if not keep_scores:
            self.scores = {RED_P:0, BLK_P:0}
        self.board        = Board()
        self.selected     = None
        self.valid_cells  = []
        self.cur_turn     = RED_P
        self.game_over    = False
        self.draw_game    = False
        self.winner       = None
        self.draw_reason  = ""
        self.move_history = []
        self.last_move    = None
        self.log          = [("--- game ready ---","sys")]
        self.paused       = False
        self.started      = False
        self.ai_thinking  = False
        self.bot_delay    = 0
        self.ai_eval      = ["Waiting for move..."]
        self.draw_det     = DrawDetector()
        depth = self.DDEPTH[self.DIFFS[self.diff_idx]]
        self.mmAI = MinimaxAI(BLK_P, depth)
        self.qAI  = QLAgent(BLK_P)
        for _ in range(40): self.qAI.train_episode()
        self._log("Press START or Space to begin","sys")

    def _log(self, text, tag=""):
        self.log.append((text,tag))
        if len(self.log)>80: self.log.pop(0)

    # ──────────────────────────────────────────────
    #  GAME CONTROLS
    # ──────────────────────────────────────────────
    def _start(self):
        if self.game_over or self.draw_game: return
        self.started=True; self.paused=False
        self._log("Game started","sys")

    def _pause(self):
        if not self.started or self.game_over or self.draw_game: return
        self.paused=not self.paused
        self._log("Paused" if self.paused else "Resumed","sys")

    def _end(self):
        self.game_over=True; self.draw_game=True
        self.draw_reason="Ended by player"
        self._log("Game ended manually","sys")

    def _undo(self):
        n=2 if self.mode=="hvb" else 1
        if len(self.move_history)<n: return
        for _ in range(n): self.move_history.pop()
        self.board=Board(); self.cur_turn=RED_P
        self.draw_det.reset()
        for mv in self.move_history:
            self.board=self.board.apply(mv)
            self.cur_turn=BLK_P if self.cur_turn==RED_P else RED_P
        self.selected=None; self.valid_cells=[]
        self.game_over=False; self.draw_game=False; self.winner=None
        self._log("--- undo ---","sys")

    def _cycle_diff(self):
        self.diff_idx=(self.diff_idx+1)%3
        self.mmAI.depth=self.DDEPTH[self.DIFFS[self.diff_idx]]
        self._log(f"Difficulty: {self.DIFFS[self.diff_idx]}","sys")

    # ──────────────────────────────────────────────
    #  MOVE EXECUTION  (with draw detection)
    # ──────────────────────────────────────────────
    def _do_move(self, move, human=False):
        self.board=self.board.apply(move)
        self.move_history.append(move)
        self.last_move=move; self.selected=None; self.valid_cells=[]
        who="RED" if self.cur_turn==RED_P else "GOLD"
        tag="player" if human else "bot"
        self._log(f"{who}: {move.notation()}",tag)

        # Draw check (must happen before win check)
        dr=self.draw_det.record(self.board,move)
        if dr:
            self.game_over=True; self.draw_game=True; self.draw_reason=dr
            self._log(f"--- {dr} ---","sys"); return

        # Win check
        opp=BLK_P if self.cur_turn==RED_P else RED_P
        if self.board.count(opp)==0 or not self.board.valid_moves(opp):
            self._end_game(self.cur_turn); return

        self.cur_turn=opp

    def _end_game(self, winner):
        self.game_over=True; self.winner=winner
        self.scores[winner]+=1
        name="RED" if winner==RED_P else "GOLD"
        self._log(f"--- {name} WINS! ---","win")

    # ──────────────────────────────────────────────
    #  BOT TURN
    # ──────────────────────────────────────────────
    def _bot_turn(self):
        if self.game_over or self.ai_thinking or self.paused or not self.started: return
        self.ai_thinking=True

        if self.mode=="ql":
            move=self.qAI.choose(self.board,greedy=True)
            for _ in range(3): self.qAI.train_episode()
            self.ai_eval=["Q-Learning agent",
                          f"Episodes: {self.qAI.episodes}",
                          f"Q-states: {self.qAI.q_states}",
                          f"Epsilon:  {self.qAI.epsilon:.3f}",
                          f"Win rate: {self.qAI.win_rate*100:.1f}%"]
        else:
            move=self.mmAI.best_move(self.board)
            d=self.DIFFS[self.diff_idx]
            if d=="Easy" and random.random()<0.38:
                ms=self.board.valid_moves(BLK_P)
                if ms: move=random.choice(ms)
            self.ai_eval=["Minimax + a-b pruning",
                          f"Depth:   {self.mmAI.depth}",
                          f"Nodes:   {self.mmAI.nodes:,}",
                          f"Eval:    {self.mmAI.last_eval:+.3f}",
                          f"Diff:    {d}"]

        self.ai_thinking=False
        if move:
            self._do_move(move,human=False)
        else:
            # No moves → current bot loses
            winner=RED_P if self.cur_turn==BLK_P else BLK_P
            self._end_game(winner)

    # ──────────────────────────────────────────────
    #  EVENTS
    # ──────────────────────────────────────────────
    def handle_events(self):
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                k=ev.key
                if k==pygame.K_ESCAPE:  pygame.quit(); sys.exit()
                if k==pygame.K_n:       self._new_game()
                if k==pygame.K_u:       self._undo()
                if k==pygame.K_SPACE:   self._pause()
                if k==pygame.K_F3:
                    self.tut_open=not self.tut_open
                    self.tut_page=0; self.tut_anim=0
                if k==pygame.K_F4:      self._cycle_diff()
                if k==pygame.K_F1:      self.mode="hvb"; self._new_game()
                if k==pygame.K_F2:      self.mode="ql";  self._new_game()
                if k==pygame.K_F5:      self.mode="bvb"; self._new_game()

            if self.tut_open and ev.type==pygame.MOUSEBUTTONDOWN:
                self._tut_click(ev.pos); continue
            if ev.type==pygame.MOUSEBUTTONDOWN:
                self._click(ev.pos)

    # button hit rects
    BTNS = {
        "start":(14,700,80,30), "pause":(100,700,80,30),
        "end":  (186,700,80,30),"new":  (14,736,80,30),
        "undo": (100,736,80,30),"tut":  (186,736,80,30),
    }

    def _click(self, pos):
        for name,(x,y,w,h) in self.BTNS.items():
            if pygame.Rect(x,y,w,h).collidepoint(pos):
                {"start":self._start,"pause":self._pause,"end":self._end,
                 "new":self._new_game,"undo":self._undo,
                 "tut":lambda: (setattr(self,'tut_open',True),
                                setattr(self,'tut_page',0),
                                setattr(self,'tut_anim',0))}[name]()
                return

        if self.game_over or self.draw_game or self.paused or not self.started: return
        bx=(pos[0]-BX)//CELL; by=(pos[1]-BY)//CELL
        if not (0<=bx<8 and 0<=by<8): return
        r,c=by,bx
        if self.mode=="hvb" and self.cur_turn!=RED_P: return
        if self.mode in ("bvb","ql"): return

        piece=self.board.get(r,c)
        is_cur=((self.cur_turn==RED_P and piece in (RED_P,RED_K)) or
                (self.cur_turn==BLK_P and piece in (BLK_P,BLK_K)))
        if is_cur:
            self.selected=(r,c)
            self.valid_cells=self.board.valid_moves_for(r,c); return
        if self.selected:
            mv=next((m for m in self.valid_cells if m.to_r==r and m.to_c==c),None)
            if mv: self._do_move(mv,human=True); return
        self.selected=None; self.valid_cells=[]

    def _tut_click(self, pos):
        bx=WIN_W//2-345; by=WIN_H//2-305
        if pygame.Rect(bx+510,by+566,170,40).collidepoint(pos):
            if self.tut_page<len(TUTORIAL_PAGES)-1:
                self.tut_page+=1; self.tut_anim=0
            else: self.tut_open=False
        if pygame.Rect(bx+10,by+566,150,40).collidepoint(pos):
            if self.tut_page>0: self.tut_page-=1; self.tut_anim=0
        if pygame.Rect(bx+650,by+5,38,38).collidepoint(pos):
            self.tut_open=False

    # ──────────────────────────────────────────────
    #  DRAWING HELPERS
    # ──────────────────────────────────────────────
    def _rr(self, surf, color, rect, r=8, a=255, border=None, bw=1):
        s=pygame.Surface((rect[2],rect[3]),pygame.SRCALPHA)
        pygame.draw.rect(s,(*color[:3],a),(0,0,rect[2],rect[3]),border_radius=r)
        surf.blit(s,(rect[0],rect[1]))
        if border:
            pygame.draw.rect(surf,border,rect,width=bw,border_radius=r)

    def _txt(self, surf, text, x, y, font, color=WHITE, anchor="tl"):
        img=font.render(str(text),True,color)
        rc=img.get_rect()
        {"c":lambda:setattr(rc,"center",(x,y)),
         "tr":lambda:setattr(rc,"topright",(x,y)),
         "mr":lambda:setattr(rc,"midright",(x,y)),
         "tl":lambda:setattr(rc,"topleft",(x,y))}[anchor]()
        surf.blit(img,rc)

    # ──────────────────────────────────────────────
    #  LEFT PANEL
    # ──────────────────────────────────────────────
    def _draw_left(self):
        S=self.screen; px,py=14,14

        self._txt(S,"CHECKERS",px,py,self.fXL,GOLD)
        self._txt(S,".AI",px+178,py+5,self.fLG,GOLD_D)
        self._txt(S,"// adversarial intelligence v2",px,py+34,self.fXS,MUTED)

        # Mode panel
        y=68
        self._rr(S,PANEL,(px,y,314,150),r=8,border=FAINT)
        self._txt(S,"// GAME MODE",px+10,y+8,self.fXS,MUTED)
        modes=[("F1","Human vs Bot","hvb"),("F2","Q-Learning Bot","ql"),("F5","Bot vs Bot","bvb")]
        for i,(key,lbl,mid) in enumerate(modes):
            my2=y+26+i*38
            act=self.mode==mid
            self._rr(S,GOLD if act else SURF3,(px+8,my2,296,30),r=5,
                     border=GOLD if act else FAINT)
            self._txt(S,key,px+18,my2+8,self.fXS,(10,10,15) if act else MUTED)
            self._txt(S,lbl,px+46,my2+8,self.fSM,(10,10,15) if act else WHITE)

        # Difficulty
        y=228
        self._rr(S,PANEL,(px,y,314,88),r=8,border=FAINT)
        self._txt(S,"// DIFFICULTY [F4]",px+10,y+8,self.fXS,MUTED)
        bw2=93
        for i,nm in enumerate(self.DIFFS):
            bx2=px+10+i*(bw2+5)
            act=i==self.diff_idx
            self._rr(S,GOLD if act else SURF3,(bx2,y+28,bw2,28),r=5,
                     border=GOLD if act else FAINT)
            self._txt(S,nm,bx2+bw2//2,y+42,self.fSM,(10,10,15) if act else WHITE,"c")
        self._txt(S,self.DDESC[self.DIFFS[self.diff_idx]],px+10,y+64,self.fXS,MUTED)

        # Score
        y=326
        self._rr(S,PANEL,(px,y,314,96),r=8,border=FAINT)
        self._txt(S,"// SCORE",px+10,y+8,self.fXS,MUTED)
        self._txt(S,"RED (You)",px+10,y+28,self.fSM,RED_C)
        self._txt(S,str(self.scores[RED_P]),px+300,y+24,self.fXL,RED_C,"mr")
        self._txt(S,"GOLD (Bot)",px+10,y+60,self.fSM,GOLD)
        self._txt(S,str(self.scores[BLK_P]),px+300,y+56,self.fXL,GOLD,"mr")

        # Draw detection meter
        y=432
        self._rr(S,PANEL,(px,y,314,78),r=8,border=FAINT)
        self._txt(S,"// DRAW DETECTION",px+10,y+8,self.fXS,MUTED)
        nc=self.draw_det.no_cap_ctr
        bw3=288; bx3=px+12; by3=y+44
        pygame.draw.rect(S,SURF3,(bx3,by3,bw3,7),border_radius=3)
        fill_w=int(min(1.0,nc/40)*bw3)
        col=RED_C if nc>30 else (ORANGE_C if nc>20 else GREEN_C)
        if fill_w>0: pygame.draw.rect(S,col,(bx3,by3,fill_w,7),border_radius=3)
        pr=max(self.draw_det.pos_count.values()) if self.draw_det.pos_count else 0
        self._txt(S,f"No-capture: {nc}/40   Repeats: {pr}/3",px+10,y+26,self.fXS,
                  RED_C if nc>30 or pr>=2 else WHITE)
        self._txt(S,f"40-move rule progress",px+10,y+58,self.fXS,MUTED)

        # START / PAUSE / END buttons
        y=694
        self._txt(S,"// GAME CONTROLS",px,y-12,self.fXS,MUTED)
        btn_cfg=[
            ("start","START",GREEN_C,(20,80,30)),
            ("pause","PAUSE",ORANGE_C,(80,50,10)),
            ("end","END",RED_C,(80,20,20)),
            ("new","NEW",( 80,160,255),(20,50,120)),
            ("undo","UNDO",MUTED,FAINT),
            ("tut","HELP",GOLD,GOLD_D),
        ]
        for name,lbl,fc,bc in btn_cfg:
            x2,y2,w2,h2=self.BTNS[name]
            self._rr(S,bc,(x2,y2,w2,h2),r=6,border=fc,bw=1)
            self._txt(S,lbl,x2+w2//2,y2+h2//2,self.fSM,fc,"c")

        if self.paused:
            self._rr(S,(80,50,10),(px,780,120,26),r=6,border=ORANGE_C)
            self._txt(S,"PAUSED",px+60,793,self.fSM,ORANGE_C,"c")
        elif not self.started:
            self._rr(S,(20,80,30),(px,780,160,26),r=6,border=GREEN_C)
            self._txt(S,"Press START",px+80,793,self.fSM,GREEN_C,"c")

    # ──────────────────────────────────────────────
    #  STATUS BAR
    # ──────────────────────────────────────────────
    def _draw_status(self):
        S=self.screen; bx,by2,bw=BX,BY-66,BOARD_PX
        self._rr(S,PANEL,(bx,by2,bw,54),r=8,border=FAINT)

        if self.draw_game:
            self._txt(S,f"DRAW: {self.draw_reason}",bx+bw//2,by2+27,self.fMD,ORANGE_C,"c")
            return
        if self.game_over and self.winner:
            nm="RED" if self.winner==RED_P else "GOLD"
            cl=RED_C if self.winner==RED_P else GOLD
            self._txt(S,f"*** {nm} WINS!  Press N for new game ***",
                      bx+bw//2,by2+27,self.fMD,cl,"c"); return
        if not self.started:
            self._txt(S,"Press START button or Space to begin",
                      bx+bw//2,by2+27,self.fMD,MUTED,"c"); return
        if self.paused:
            self._txt(S,"PAUSED — press PAUSE or Space to resume",
                      bx+bw//2,by2+27,self.fMD,ORANGE_C,"c"); return

        dot=RED_C if self.cur_turn==RED_P else GOLD
        pygame.draw.circle(S,dot,(bx+22,by2+27),9)
        if self.ai_thinking:
            dots="."*(int(time.time()*3)%4)
            msg=f"AI computing{dots}"
        elif self.mode=="hvb" and self.cur_turn==RED_P:
            msg="Your turn — click a piece"
        elif self.mode=="hvb":
            msg="AI is thinking..."
        else:
            nm="RED" if self.cur_turn==RED_P else "GOLD"
            msg=f"{nm}'s turn (bot)"
        self._txt(S,msg,bx+40,by2+16,self.fMD,WHITE if not self.ai_thinking else MUTED)
        rc=self.board.count(RED_P); bc=self.board.count(BLK_P)
        self._txt(S,f"Red:{rc}  Gold:{bc}  depth={self.mmAI.depth}",
                  bx+bw-10,by2+27,self.fXS,MUTED,"mr")

    # ──────────────────────────────────────────────
    #  BOARD
    # ──────────────────────────────────────────────
    def _draw_board(self):
        S=self.screen
        self._rr(S,(0,0,0),(BX-4,BY-4,BOARD_PX+8,BOARD_PX+8),r=6,a=160)
        pygame.draw.rect(S,GOLD_D,(BX-2,BY-2,BOARD_PX+4,BOARD_PX+4),width=2,border_radius=4)

        vt={(m.to_r,m.to_c) for m in self.valid_cells}
        dimmed=self.paused or not self.started

        for r in range(8):
            for c in range(8):
                x=BX+c*CELL; y=BY+r*CELL
                base=LIGHT_SQ if (r+c)%2==0 else DARK_SQ
                if dimmed:
                    pygame.draw.rect(S,(base[0]//2,base[1]//2,base[2]//2),(x,y,CELL,CELL))
                    continue
                pygame.draw.rect(S,base,(x,y,CELL,CELL))
                if self.last_move and (r,c) in [(self.last_move.from_r,self.last_move.from_c),
                                                 (self.last_move.to_r,self.last_move.to_c)]:
                    ov=pygame.Surface((CELL,CELL),pygame.SRCALPHA); ov.fill((*GOLD,40)); S.blit(ov,(x,y))
                if self.selected==(r,c):
                    ov=pygame.Surface((CELL,CELL),pygame.SRCALPHA); ov.fill((*GOLD,85)); S.blit(ov,(x,y))
                if (r,c) in vt:
                    ov=pygame.Surface((CELL,CELL),pygame.SRCALPHA); ov.fill((60,200,60,55)); S.blit(ov,(x,y))
                    pygame.draw.circle(S,GREEN_C,(x+CELL//2,y+CELL//2),11)
                    pygame.draw.circle(S,(150,255,150),(x+CELL//2,y+CELL//2),11,2)

        if dimmed:
            # Show PAUSED text on board
            msg="PAUSED" if self.paused else "READY"
            col=ORANGE_C if self.paused else GREEN_C
            overlay=self.fXL.render(msg,True,col)
            S.blit(overlay,overlay.get_rect(center=(BX+BOARD_PX//2,BY+BOARD_PX//2)))
            return

        for r in range(8):
            for c in range(8):
                p=self.board.get(r,c)
                if p==EMPTY: continue
                cx=BX+c*CELL+CELL//2; cy=BY+r*CELL+CELL//2
                is_r=p in (RED_P,RED_K); is_k=p in (RED_K,BLK_K)
                pygame.draw.circle(S,(0,0,0),(cx+3,cy+5),CELL//2-4)
                pygame.draw.circle(S,RED_D if is_r else GOLD_D,(cx,cy),CELL//2-3)
                pygame.draw.circle(S,(210,50,50) if is_r else (195,160,45),(cx,cy),CELL//2-7)
                pygame.draw.circle(S,(245,100,100) if is_r else (245,210,90),
                                   (cx-CELL//8,cy-CELL//8),CELL//5)
                if self.selected==(r,c):
                    pygame.draw.circle(S,GOLD_L,(cx,cy),CELL//2-2,3)
                if is_k:
                    kl=self.fSM.render("K",True,WHITE)
                    S.blit(kl,kl.get_rect(center=(cx,cy)))

        for i in range(8):
            lbl=self.fXS.render(str(8-i),True,MUTED)
            S.blit(lbl,(BX-16,BY+i*CELL+CELL//2-6))
            lbl=self.fXS.render(chr(ord('a')+i),True,MUTED)
            S.blit(lbl,(BX+i*CELL+CELL//2-4,BY+BOARD_PX+6))

    # ──────────────────────────────────────────────
    #  RIGHT PANEL
    # ──────────────────────────────────────────────
    def _draw_right(self):
        S=self.screen; px=BX+BOARD_PX+20; pw=WIN_W-px-14; py=14

        # Piece count
        y=py
        self._rr(S,PANEL,(px,y,pw,92),r=8,border=FAINT)
        self._txt(S,"// PIECE COUNT",px+10,y+8,self.fXS,MUTED)
        rc=self.board.count(RED_P); bc=self.board.count(BLK_P)
        self._txt(S,f"RED   {rc}",px+10,y+26,self.fSM,RED_C)
        self._txt(S,f"GOLD  {bc}",px+10,y+50,self.fSM,GOLD)
        tot=max(rc+bc,1); bw2=pw-20; bx2=px+10; by3=y+74
        pygame.draw.rect(S,SURF3,(bx2,by3,bw2,7),border_radius=3)
        rw=int(bw2*rc/tot)
        pygame.draw.rect(S,RED_C,(bx2,by3,rw,7),border_radius=3)
        if bc>0: pygame.draw.rect(S,GOLD,(bx2+rw,by3,int(bw2*bc/tot),7),border_radius=3)

        # Q stats
        y=py+102
        self._rr(S,PANEL,(px,y,pw,140),r=8,border=FAINT)
        self._txt(S,"// Q-LEARNING",px+10,y+8,self.fXS,MUTED)
        for i,(k,v) in enumerate([("episodes",str(self.qAI.episodes)),
                                   ("q-states",str(self.qAI.q_states)),
                                   ("epsilon",f"{self.qAI.epsilon:.4f}"),
                                   ("win rate",f"{self.qAI.win_rate*100:.1f}%")]):
            ry=y+28+i*26
            self._txt(S,k,px+10,ry,self.fXS,MUTED)
            self._txt(S,v,px+pw-10,ry,self.fSM,WHITE,"mr")
        pygame.draw.rect(S,SURF3,(px+10,y+130,pw-20,5),border_radius=2)
        p2=min(1.0,self.qAI.episodes/500)
        pygame.draw.rect(S,GOLD,(px+10,y+130,int((pw-20)*p2),5),border_radius=2)

        # AI eval
        y=py+252
        self._rr(S,PANEL,(px,y,pw,142),r=8,border=FAINT)
        self._txt(S,"// AI EVAL",px+10,y+8,self.fXS,MUTED)
        for i,ln in enumerate(self.ai_eval):
            self._txt(S,ln,px+10,y+28+i*22,self.fXS,WHITE)

        # Algo badges
        y=py+404; bx3=px
        for lbl,act in [("MINIMAX",True),("ALPHA-BETA",True),
                         ("Q-LEARN",self.mode=="ql"),("CSP",True),("HEURISTIC",True)]:
            tw=self.fXS.size(lbl)[0]+12
            self._rr(S,GOLD if act else SURF3,(bx3,y,tw,18),r=3,
                     border=GOLD if act else FAINT,bw=1)
            self._txt(S,lbl,bx3+6,y+4,self.fXS,GOLD if act else MUTED)
            bx3+=tw+5
            if bx3+60>px+pw: bx3=px; y+=22

        # Move log
        y=py+442; log_h=WIN_H-y-14
        self._rr(S,PANEL,(px,y,pw,log_h),r=8,border=FAINT)
        self._txt(S,"// MOVE LOG",px+10,y+8,self.fXS,MUTED)
        clip=S.get_clip(); S.set_clip(pygame.Rect(px+4,y+24,pw-8,log_h-28))
        vis=self.log[-max(1,(log_h-32)//16):]
        for i,(txt,tag) in enumerate(vis):
            cl=(GOLD if tag=="bot" else
                (100,180,255) if tag=="player" else
                (220,80,80) if tag=="win" else
                (ORANGE_C if tag=="sys" else MUTED))
            self._txt(S,txt,px+10,y+24+i*16,self.fXS,cl)
        S.set_clip(clip)

    # ──────────────────────────────────────────────
    #  TUTORIAL OVERLAY
    # ──────────────────────────────────────────────
    def _draw_tutorial(self):
        S=self.screen
        dim=pygame.Surface((WIN_W,WIN_H),pygame.SRCALPHA); dim.fill((0,0,0,210)); S.blit(dim,(0,0))

        bw,bh=700,630; bx=WIN_W//2-bw//2; by=WIN_H//2-bh//2
        self._rr(S,(16,16,28),(bx,by,bw,bh),r=14,border=GOLD_D,bw=1)

        page=TUTORIAL_PAGES[self.tut_page]; self.tut_anim+=1

        # Close X
        self._rr(S,SURF3,(bx+bw-44,by+8,36,36),r=6,border=FAINT)
        self._txt(S,"X",bx+bw-26,by+26,self.fSM,MUTED,"c")

        # Title
        self._txt(S,page["title"],bx+20,by+18,self.fLG,WHITE)
        pygame.draw.line(S,GOLD_D,(bx+16,by+50),(bx+bw-16,by+50))

        # Mini board (left)
        mb=220; mbx=bx+18; mby=by+60; mbc=mb//8
        sc=_scene_data(page["scene"])
        for r in range(8):
            for c in range(8):
                x=mbx+c*mbc; y=mby+r*mbc
                pygame.draw.rect(S,LIGHT_SQ if (r+c)%2==0 else DARK_SQ,(x,y,mbc,mbc))

        for (dr2,dc2) in sc["dots"]:
            cx=mbx+dc2*mbc+mbc//2; cy=mby+dr2*mbc+mbc//2
            pygame.draw.circle(S,(40,180,40),(cx,cy),mbc//3-1)
            pygame.draw.circle(S,GREEN_C,(cx,cy),mbc//3-1,2)

        at=(self.tut_anim%90)/90.0
        for idx,(fr,fc,tr,tc) in enumerate(sc["arrows"]):
            frac=min(1.0,max(0.0,at*2-idx*0.4))
            sx=mbx+fc*mbc+mbc//2; sy=mby+fr*mbc+mbc//2
            ex=mbx+tc*mbc+mbc//2; ey=mby+tr*mbc+mbc//2
            ex2=int(sx+(ex-sx)*frac); ey2=int(sy+(ey-sy)*frac)
            if frac>0.05:
                pygame.draw.line(S,GOLD_L,(sx,sy),(ex2,ey2),3)
                if frac>0.88:
                    ang=math.atan2(ey-sy,ex-sx)
                    for da in [0.5,-0.5]:
                        pygame.draw.line(S,GOLD_L,(ex2,ey2),
                            (int(ex2-12*math.cos(ang+da)),int(ey2-12*math.sin(ang+da))),2)

        for (pr,pc,pt) in sc["pieces"]:
            cx=mbx+pc*mbc+mbc//2; cy=mby+pr*mbc+mbc//2
            is_r=pt in (RED_P,RED_K); is_k=pt in (RED_K,BLK_K)
            pygame.draw.circle(S,(0,0,0),(cx+2,cy+3),mbc//2-2)
            pygame.draw.circle(S,RED_D if is_r else GOLD_D,(cx,cy),mbc//2-2)
            pygame.draw.circle(S,(210,50,50) if is_r else (195,160,45),(cx,cy),mbc//2-5)
            if is_k:
                kl=self.fXS.render("K",True,WHITE); S.blit(kl,kl.get_rect(center=(cx,cy)))

        pygame.draw.rect(S,GOLD_D,(mbx,mby,mb,mb),width=2)
        self._txt(S,"Board Preview",mbx+mb//2,mby+mb+8,self.fXS,MUTED,"c")

        # Text (right half)
        tx=bx+258; ty=by+62
        for i,ln in enumerate(page["lines"]):
            col=ORANGE_C if ln.startswith("WARNING") or ln.startswith("*") else (MUTED if not ln else WHITE)
            self._txt(S,ln,tx,ty+i*30,self.fSM,col)

        # Page dots
        n=len(TUTORIAL_PAGES)
        for i in range(n):
            cx2=bx+bw//2-n*12+i*24; cy2=by+bh-48
            pygame.draw.circle(S,GOLD if i==self.tut_page else SURF3,(cx2,cy2),7)
            pygame.draw.circle(S,GOLD_D,(cx2,cy2),7,1)

        self._txt(S,f"{self.tut_page+1}/{n}",bx+bw//2,by+bh-24,self.fXS,MUTED,"c")

        if self.tut_page>0:
            self._rr(S,SURF3,(bx+10,by+bh-48,150,36),r=6,border=FAINT)
            self._txt(S,"< Previous",bx+85,by+bh-30,self.fSM,WHITE,"c")

        lbl="Close" if self.tut_page==n-1 else "Next >"
        self._rr(S,GOLD,(bx+520,by+bh-48,170,36),r=6)
        self._txt(S,lbl,bx+605,by+bh-30,self.fSM,(10,10,15),"c")

    # ──────────────────────────────────────────────
    #  MAIN DRAW
    # ──────────────────────────────────────────────
    def draw(self):
        self.screen.fill(BG)
        self._draw_left()
        self._draw_status()
        self._draw_board()
        self._draw_right()
        if self.tut_open: self._draw_tutorial()
        pygame.display.flip()

    # ──────────────────────────────────────────────
    #  MAIN LOOP
    # ──────────────────────────────────────────────
    def run(self):
        while True:
            self.handle_events()
            if (self.started and not self.paused
                    and not self.game_over and not self.draw_game
                    and not self.tut_open):
                if self.mode=="hvb" and self.cur_turn==BLK_P:
                    if self.bot_delay<=0: self._bot_turn(); self.bot_delay=FPS//2
                    else: self.bot_delay-=1
                elif self.mode in ("ql","bvb"):
                    if self.bot_delay<=0: self._bot_turn(); self.bot_delay=max(4,FPS//3)
                    else: self.bot_delay-=1
            else:
                self.bot_delay=0
            self.draw()
            self.clock.tick(FPS)


if __name__=="__main__":
    game=CheckersGame()
    game.run()
