"""
俄罗斯方块 - Python Pygame 版
操作说明：
  ← →    左右移动
  ↓       加速下落
  ↑       旋转
  空格     直接落到底部
  C       暂存（Hold）
  P       暂停/继续
  R/Enter  游戏结束后重新开始
  ESC     退出游戏
"""

import pygame
import random
import sys

# ==================== 常量设置 ====================
# 每个格子的像素大小
CELL_SIZE = 30
# 游戏区域列数和行数（标准俄罗斯方块 10x20）
COLS = 10
ROWS = 20
# 侧边栏宽度（用于显示分数、下一个方块等）
SIDEBAR_WIDTH = 200
# 窗口大小
WINDOW_WIDTH = COLS * CELL_SIZE + SIDEBAR_WIDTH
WINDOW_HEIGHT = ROWS * CELL_SIZE

# 帧率
FPS = 60

# ==================== 颜色定义 ====================
BLACK      = (0,   0,   0)
WHITE      = (255, 255, 255)
GRAY       = (128, 128, 128)
DARK_GRAY  = (40,  40,  40)
BG_COLOR   = (20,  20,  30)
GRID_COLOR = (40,  40,  55)

# 7种方块的颜色（对应 I, O, T, S, Z, J, L）
PIECE_COLORS = {
    "I": (0,   240, 240),   # 青色
    "O": (240, 240, 0),     # 黄色
    "T": (160, 0,   240),   # 紫色
    "S": (0,   240, 0),     # 绿色
    "Z": (240, 0,   0),     # 红色
    "J": (0,   0,   240),   # 蓝色
    "L": (240, 160, 0),     # 橙色
}

# ==================== 方块形状定义 ====================
# 每种方块的所有旋转状态（用坐标偏移表示）
SHAPES = {
    "I": [
        [(0, 1), (1, 1), (2, 1), (3, 1)],  # 横
        [(2, 0), (2, 1), (2, 2), (2, 3)],  # 竖
        [(0, 2), (1, 2), (2, 2), (3, 2)],  # 横
        [(1, 0), (1, 1), (1, 2), (1, 3)],  # 竖
    ],
    "O": [
        [(1, 0), (2, 0), (1, 1), (2, 1)],  # 四个方向都一样
        [(1, 0), (2, 0), (1, 1), (2, 1)],
        [(1, 0), (2, 0), (1, 1), (2, 1)],
        [(1, 0), (2, 0), (1, 1), (2, 1)],
    ],
    "T": [
        [(0, 1), (1, 1), (2, 1), (1, 0)],  # T 朝上
        [(1, 0), (1, 1), (1, 2), (2, 1)],  # T 朝右
        [(0, 1), (1, 1), (2, 1), (1, 2)],  # T 朝下
        [(1, 0), (1, 1), (1, 2), (0, 1)],  # T 朝左
    ],
    "S": [
        [(1, 0), (2, 0), (0, 1), (1, 1)],
        [(1, 0), (1, 1), (2, 1), (2, 2)],
        [(1, 1), (2, 1), (0, 2), (1, 2)],
        [(0, 0), (0, 1), (1, 1), (1, 2)],
    ],
    "Z": [
        [(0, 0), (1, 0), (1, 1), (2, 1)],
        [(2, 0), (1, 1), (2, 1), (1, 2)],
        [(0, 1), (1, 1), (1, 2), (2, 2)],
        [(1, 0), (0, 1), (1, 1), (0, 2)],
    ],
    "J": [
        [(0, 0), (0, 1), (1, 1), (2, 1)],
        [(1, 0), (2, 0), (1, 1), (1, 2)],
        [(0, 1), (1, 1), (2, 1), (2, 2)],
        [(1, 0), (1, 1), (0, 2), (1, 2)],
    ],
    "L": [
        [(2, 0), (0, 1), (1, 1), (2, 1)],
        [(1, 0), (1, 1), (1, 2), (2, 2)],
        [(0, 1), (1, 1), (2, 1), (0, 2)],
        [(0, 0), (1, 0), (1, 1), (1, 2)],
    ],
}

# 每种方块对应的颜色名
PIECE_COLOR_NAMES = {
    "I": "I", "O": "O", "T": "T", "S": "S",
    "Z": "Z", "J": "J", "L": "L",
}

# 每个等级对应的下落速度（毫秒/格），等级越高速度越快
LEVEL_SPEEDS = [
    800, 720, 630, 550, 470, 380, 300, 220, 150, 100,
    80, 70, 60, 50, 40, 30, 20, 15, 10, 5,
]

# 消行得分（消1行=100分，2行=300分，3行=500分，4行=800分）
LINE_SCORES = {1: 100, 2: 300, 3: 500, 4: 800}


# ==================== 方块类 ====================
class Piece:
    """表示一个正在下落的俄罗斯方块"""

    def __init__(self, shape_name):
        self.shape_name = shape_name
        self.rotation = 0          # 当前旋转状态 0~3
        self.color = PIECE_COLORS[shape_name]
        # 初始位置：方块出现在顶部中间
        self.x = COLS // 2 - 2
        self.y = 0

    def get_cells(self):
        """获取当前方块占据的所有格子坐标"""
        cells = SHAPES[self.shape_name][self.rotation]
        return [(self.x + cx, self.y + cy) for cx, cy in cells]

    def get_cells_at(self, dx, dy, rotation=None):
        """获取偏移后的方块格子坐标"""
        if rotation is None:
            rotation = self.rotation
        cells = SHAPES[self.shape_name][rotation]
        return [(self.x + dx + cx, self.y + dy + cy) for cx, cy in cells]


# ==================== 游戏主类 ====================
class TetrisGame:
    """俄罗斯方块游戏"""

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("俄罗斯方块")
        self.clock = pygame.time.Clock()

        # 设置字体（pygame 字体名为全小写无空格格式）
        available = pygame.font.get_fonts()
        font_name = None
        for name in ["microsoftyahei", "microsoftyaheiui", "simhei", "dengxian"]:
            if name in available:
                font_name = name
                break
        if font_name is None:
            font_name = available[0] if available else None
        self.font_large = pygame.font.SysFont(font_name, 36, bold=True)
        self.font_medium = pygame.font.SysFont(font_name, 24)
        self.font_small = pygame.font.SysFont(font_name, 18)
        print(f"[INFO] 使用字体: {font_name}")

        self.reset_game()

    def reset_game(self):
        """重置游戏状态"""
        # 游戏面板（10x20的二维数组，None表示空，否则存颜色）
        self.board = [[None for _ in range(COLS)] for _ in range(ROWS)]
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.paused = False

        # 方块包（7-bag 随机算法）
        self.bag = []

        # 当前方块和下一个方块
        self.current_piece = self._new_piece()
        self.next_piece = self._new_piece()
        self.hold_piece = None
        self.can_hold = True  # 防止连续按C交换

        # 下落计时器
        self.fall_timer = 0
        self.fall_speed = LEVEL_SPEEDS[0]

        # 消行动画
        self.clearing_lines = []
        self.clear_anim_timer = 0

    def _fill_bag(self):
        """使用 7-bag 算法填充方块包"""
        bag = list(SHAPES.keys())
        random.shuffle(bag)
        return bag

    def _new_piece(self):
        """从方块包中取出一个新方块"""
        if not self.bag:
            self.bag = self._fill_bag()
        shape_name = self.bag.pop()
        return Piece(shape_name)

    def _is_valid_position(self, cells):
        """检查一组格子坐标是否都在合法位置且没有碰撞"""
        for x, y in cells:
            if x < 0 or x >= COLS or y >= ROWS:
                return False
            if y >= 0 and self.board[y][x] is not None:
                return False
        return True

    def _lock_piece(self):
        """将当前方块锁定到面板上"""
        for x, y in self.current_piece.get_cells():
            if y < 0:
                self.game_over = True
                return
            self.board[y][x] = self.current_piece.color

        # 检查消行
        self._check_lines()

        # 生成新方块
        self.current_piece = self.next_piece
        self.next_piece = self._new_piece()
        self.can_hold = True

        # 检查新方块是否能放下（游戏结束判定）
        if not self._is_valid_position(self.current_piece.get_cells()):
            self.game_over = True

    def _check_lines(self):
        """检查并消除满行"""
        full_lines = []
        for y in range(ROWS):
            if all(cell is not None for cell in self.board[y]):
                full_lines.append(y)

        if full_lines:
            self.clearing_lines = full_lines
            self.clear_anim_timer = 300  # 300ms 动画时间

    def _remove_lines(self):
        """消除动画结束后真正移除行"""
        count = len(self.clearing_lines)
        # 从上到下排序，依次移除
        for y in sorted(self.clearing_lines, reverse=True):
            self.board.pop(y)
            self.board.insert(0, [None for _ in range(COLS)])

        # 更新分数
        self.lines_cleared += count
        self.score += LINE_SCORES.get(count, 0) * self.level

        # 更新等级（每消10行升一级）
        self.level = min(self.lines_cleared // 10 + 1, len(LEVEL_SPEEDS))
        self.fall_speed = LEVEL_SPEEDS[min(self.level - 1, len(LEVEL_SPEEDS) - 1)]

        self.clearing_lines = []

    def _move(self, dx, dy):
        """尝试移动方块，成功返回True"""
        new_cells = self.current_piece.get_cells_at(dx, dy)
        if self._is_valid_position(new_cells):
            self.current_piece.x += dx
            self.current_piece.y += dy
            return True
        return False

    def _rotate(self):
        """旋转方块（带简单的墙踢检测）"""
        new_rotation = (self.current_piece.rotation + 1) % 4
        # 尝试原位和几个偏移位置（简单墙踢）
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (-2, 0), (2, 0)]:
            new_cells = self.current_piece.get_cells_at(dx, dy, new_rotation)
            if self._is_valid_position(new_cells):
                self.current_piece.rotation = new_rotation
                self.current_piece.x += dx
                self.current_piece.y += dy
                return

    def _hard_drop(self):
        """直接落到底部"""
        drop_distance = 0
        while self._move(0, 1):
            drop_distance += 1
        self.score += drop_distance * 2  # 硬降加分
        self._lock_piece()

    def _get_ghost_y(self):
        """获取幽灵方块（投影）的Y位置"""
        ghost_y = self.current_piece.y
        while True:
            cells = SHAPES[self.current_piece.shape_name][self.current_piece.rotation]
            new_cells = [(self.current_piece.x + cx, ghost_y + 1 + cy) for cx, cy in cells]
            if not self._is_valid_position(new_cells):
                break
            ghost_y += 1
        return ghost_y

    def _hold(self):
        """暂存方块"""
        if not self.can_hold:
            return
        if self.hold_piece is None:
            self.hold_piece = self.current_piece.shape_name
            self.current_piece = self.next_piece
            self.next_piece = self._new_piece()
        else:
            old_hold = self.hold_piece
            self.hold_piece = self.current_piece.shape_name
            self.current_piece = Piece(old_hold)
        self.can_hold = False

    # ==================== 绘制方法 ====================

    def _draw_cell(self, x, y, color, alpha=255):
        """绘制一个格子"""
        rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
        # 主体颜色
        surface = pygame.Surface((CELL_SIZE, CELL_SIZE))
        surface.fill(color)
        if alpha < 255:
            surface.set_alpha(alpha)
        self.screen.blit(surface, rect)

        # 画边框和高光效果
        border_color = tuple(max(0, c - 40) for c in color)
        highlight_color = tuple(min(255, c + 40) for c in color)
        pygame.draw.rect(self.screen, border_color, rect, 2)
        # 左上高光
        pygame.draw.line(self.screen, highlight_color,
                         (rect.x + 2, rect.y + 2), (rect.x + CELL_SIZE - 3, rect.y + 2))
        pygame.draw.line(self.screen, highlight_color,
                         (rect.x + 2, rect.y + 2), (rect.x + 2, rect.y + CELL_SIZE - 3))

    def _draw_board(self):
        """绘制游戏面板"""
        # 背景
        board_rect = pygame.Rect(0, 0, COLS * CELL_SIZE, ROWS * CELL_SIZE)
        pygame.draw.rect(self.screen, BG_COLOR, board_rect)

        # 网格线
        for x in range(COLS + 1):
            pygame.draw.line(self.screen, GRID_COLOR,
                             (x * CELL_SIZE, 0), (x * CELL_SIZE, ROWS * CELL_SIZE))
        for y in range(ROWS + 1):
            pygame.draw.line(self.screen, GRID_COLOR,
                             (0, y * CELL_SIZE), (COLS * CELL_SIZE, y * CELL_SIZE))

        # 已锁定的方块
        for y in range(ROWS):
            for x in range(COLS):
                if self.board[y][x] is not None:
                    if y in self.clearing_lines:
                        # 消行动画：闪烁效果
                        flash = int(self.clear_anim_timer / 50) % 2
                        if flash:
                            self._draw_cell(x, y, WHITE)
                        else:
                            self._draw_cell(x, y, self.board[y][x])
                    else:
                        self._draw_cell(x, y, self.board[y][x])

    def _draw_ghost(self):
        """绘制幽灵方块（投影）"""
        if self.current_piece is None or self.game_over:
            return
        ghost_y = self._get_ghost_y()
        if ghost_y == self.current_piece.y:
            return
        cells = SHAPES[self.current_piece.shape_name][self.current_piece.rotation]
        for cx, cy in cells:
            x = self.current_piece.x + cx
            y = ghost_y + cy
            if y >= 0:
                rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                ghost_surface = pygame.Surface((CELL_SIZE, CELL_SIZE))
                ghost_surface.fill(self.current_piece.color)
                ghost_surface.set_alpha(50)
                self.screen.blit(ghost_surface, rect)
                pygame.draw.rect(self.screen, (*self.current_piece.color, 100),
                                 rect, 1)

    def _draw_current_piece(self):
        """绘制当前下落的方块"""
        if self.current_piece is None:
            return
        for x, y in self.current_piece.get_cells():
            if y >= 0:
                self._draw_cell(x, y, self.current_piece.color)

    def _draw_sidebar(self):
        """绘制侧边栏信息"""
        sidebar_x = COLS * CELL_SIZE + 15

        # 分隔线
        pygame.draw.line(self.screen, GRAY,
                         (COLS * CELL_SIZE, 0), (COLS * CELL_SIZE, WINDOW_HEIGHT))

        # 分数
        self._draw_text("分数", sidebar_x, 15, self.font_medium, WHITE)
        self._draw_text(str(self.score), sidebar_x, 45, self.font_large, (255, 220, 50))

        # 等级
        self._draw_text("等级", sidebar_x, 100, self.font_medium, WHITE)
        self._draw_text(str(self.level), sidebar_x, 130, self.font_large, (50, 220, 255))

        # 消行数
        self._draw_text("消行", sidebar_x, 185, self.font_medium, WHITE)
        self._draw_text(str(self.lines_cleared), sidebar_x, 215, self.font_large, (50, 255, 120))

        # 下一个方块
        self._draw_text("下一个", sidebar_x, 280, self.font_medium, WHITE)
        self._draw_mini_piece(self.next_piece.shape_name, sidebar_x + 10, 315)

        # 暂存方块
        self._draw_text("暂存 (C)", sidebar_x, 420, self.font_medium, WHITE)
        if self.hold_piece:
            self._draw_mini_piece(self.hold_piece, sidebar_x + 10, 455)

        # 操作说明
        controls_y = 560
        self._draw_text("操作说明:", sidebar_x, controls_y, self.font_small, GRAY)
        controls = [
            "← →  移动",
            "↑    旋转",
            "↓    加速",
            "空格  硬降",
            "C    暂存",
            "P    暂停",
            "R/Enter 重启",
        ]
        for i, text in enumerate(controls):
            self._draw_text(text, sidebar_x, controls_y + 25 + i * 22,
                            self.font_small, GRAY)

    def _draw_mini_piece(self, shape_name, x, y):
        """在侧边栏绘制小方块预览"""
        color = PIECE_COLORS[shape_name]
        cells = SHAPES[shape_name][0]
        mini_size = 20
        for cx, cy in cells:
            rect = pygame.Rect(x + cx * mini_size, y + cy * mini_size,
                               mini_size, mini_size)
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, tuple(max(0, c - 40) for c in color),
                             rect, 1)

    def _draw_text(self, text, x, y, font, color):
        """绘制文字"""
        surface = font.render(text, True, color)
        self.screen.blit(surface, (x, y))

    def _draw_game_over(self):
        """绘制游戏结束画面"""
        # 半透明遮罩
        overlay = pygame.Surface((COLS * CELL_SIZE, WINDOW_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(180)
        self.screen.blit(overlay, (0, 0))

        # 游戏结束文字
        game_over_text = self.font_large.render("游戏结束", True, (255, 60, 60))
        rect = game_over_text.get_rect(center=(COLS * CELL_SIZE // 2, WINDOW_HEIGHT // 2 - 40))
        self.screen.blit(game_over_text, rect)

        score_text = self.font_medium.render(f"最终分数: {self.score}", True, WHITE)
        rect = score_text.get_rect(center=(COLS * CELL_SIZE // 2, WINDOW_HEIGHT // 2 + 10))
        self.screen.blit(score_text, rect)

        restart_text = self.font_small.render("按 R 或 Enter 重新开始", True, GRAY)
        rect = restart_text.get_rect(center=(COLS * CELL_SIZE // 2, WINDOW_HEIGHT // 2 + 50))
        self.screen.blit(restart_text, rect)

    def _draw_paused(self):
        """绘制暂停画面"""
        overlay = pygame.Surface((COLS * CELL_SIZE, WINDOW_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(150)
        self.screen.blit(overlay, (0, 0))

        pause_text = self.font_large.render("已暂停", True, (255, 220, 50))
        rect = pause_text.get_rect(center=(COLS * CELL_SIZE // 2, WINDOW_HEIGHT // 2))
        self.screen.blit(pause_text, rect)

        hint_text = self.font_small.render("按 P 继续", True, GRAY)
        rect = hint_text.get_rect(center=(COLS * CELL_SIZE // 2, WINDOW_HEIGHT // 2 + 40))
        self.screen.blit(hint_text, rect)

    # ==================== 游戏主循环 ====================

    def run(self):
        """游戏主循环"""
        while True:
            dt = self.clock.tick(FPS)  # 每帧间隔（毫秒）

            # 事件处理
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type != pygame.KEYDOWN:
                    continue

                # ESC 退出游戏（任何时候都生效）
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

                # R 键或 Enter 键重新开始游戏（游戏结束时生效）
                if self.game_over:
                    if event.key in (pygame.K_r, pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.reset_game()
                        pygame.event.clear()  # 清空积压事件，防止干扰
                    continue

                # P 键暂停/继续
                if event.key == pygame.K_p:
                    self.paused = not self.paused
                    continue

                # 暂停时不处理其他按键
                if self.paused:
                    continue

                # 游戏操作
                if event.key == pygame.K_LEFT:
                    self._move(-1, 0)
                elif event.key == pygame.K_RIGHT:
                    self._move(1, 0)
                elif event.key == pygame.K_DOWN:
                    if self._move(0, 1):
                        self.score += 1  # 软降加分
                elif event.key == pygame.K_UP:
                    self._rotate()
                elif event.key == pygame.K_SPACE:
                    self._hard_drop()
                elif event.key == pygame.K_c:
                    self._hold()

            # 后备机制：通过轮询键盘状态检测 R/Enter 键（解决输入法拦截事件的问题）
            if self.game_over:
                keys = pygame.key.get_pressed()
                if keys[pygame.K_r] or keys[pygame.K_RETURN] or keys[pygame.K_KP_ENTER]:
                    self.reset_game()
                    pygame.event.clear()
                    pygame.time.wait(200)  # 等待200ms防止重复触发

            if self.game_over or self.paused:
                self._draw_board()
                self._draw_current_piece()
                self._draw_sidebar()
                if self.game_over:
                    self._draw_game_over()
                else:
                    self._draw_paused()
                pygame.display.flip()
                continue

            # 消行动画处理
            if self.clearing_lines:
                self.clear_anim_timer -= dt
                if self.clear_anim_timer <= 0:
                    self._remove_lines()
                self._draw_board()
                self._draw_current_piece()
                self._draw_sidebar()
                pygame.display.flip()
                continue

            # 自动下落
            self.fall_timer += dt
            if self.fall_timer >= self.fall_speed:
                self.fall_timer = 0
                if not self._move(0, 1):
                    self._lock_piece()

            # 绘制
            self._draw_board()
            self._draw_ghost()
            self._draw_current_piece()
            self._draw_sidebar()
            pygame.display.flip()


# ==================== 启动游戏 ====================
if __name__ == "__main__":
    game = TetrisGame()
    game.run()
