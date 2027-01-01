import ctypes as ct
import sys
import winreg
from ctypes import wintypes as w
from pathlib import Path
from time import monotonic
from math import cos, hypot, pi, sin
from random import uniform

from PySide6.QtCore import QPoint, QPointF, Qt, QTimer, QSize, QSettings, QLockFile, QStandardPaths
from PySide6.QtGui import QCursor, QIcon, QPainter, QPixmap, QTransform
from PySide6.QtWidgets import (QApplication, QMenu, QSystemTrayIcon, QWidget, QDialog,
                               QLineEdit, QVBoxLayout, QGridLayout, QLabel, QToolButton,
                               QButtonGroup, QCheckBox, QDialogButtonBox, QMessageBox)

user = ct.WinDLL('user32', use_last_error=True)
user.GetForegroundWindow.restype = w.HWND
user.GetWindowRect.argtypes = [w.HWND, ct.POINTER(w.RECT)]
user.IsIconic.argtypes = [w.HWND]
user.GetShellWindow.restype = w.HWND
user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
dwm = ct.WinDLL('dwmapi')
dwm.DwmGetWindowAttribute.argtypes = [w.HWND, w.DWORD, ct.c_void_p, w.DWORD]

GAITS = ('walk', 'run')
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
RUN_NAME = 'CatPet'
POSES = ['idle', 'blink', 'alert', 'crouch', 'jump', 'drowsy', 'sleep',
         'wash', 'look', 'pet', 'drag']


class RawInputDevice(ct.Structure):
    _fields_ = [('page', w.USHORT), ('usage', w.USHORT),
                ('flags', w.DWORD), ('target', w.HWND)]


def listen_for_typing(hwnd):
    # Keyboard activity only. WM_INPUT is sufficient, so the payload is never read.
    keyboard = RawInputDevice(1, 6, 0x100, hwnd)
    if not user.RegisterRawInputDevices(ct.byref(keyboard), 1, ct.sizeof(keyboard)):
        raise ct.WinError(ct.get_last_error())


def direction(delta, threshold):
    return int(delta > threshold) - int(delta < -threshold)


def perch(own):
    hwnd = user.GetForegroundWindow()
    rect = w.RECT()
    name = ct.create_unicode_buffer(128)
    user.GetClassNameW(hwnd, name, len(name))
    valid = (hwnd and hwnd != own and hwnd != user.GetShellWindow()
             and not user.IsIconic(hwnd)
             and name.value not in ('Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd'))
    if valid and dwm.DwmGetWindowAttribute(hwnd, 9, ct.byref(rect), ct.sizeof(rect)):
        valid = user.GetWindowRect(hwnd, ct.byref(rect))
    screen = QApplication.primaryScreen()
    if valid:
        # Windows reports physical pixels. Qt keeps the monitor origin in desktop coordinates.
        for candidate in QApplication.screens():
            bounds = candidate.geometry()
            scale = candidate.devicePixelRatio()
            if (bounds.x() <= (rect.left+rect.right)/2 < bounds.x()+bounds.width()*scale
                    and bounds.y() <= rect.top < bounds.y()+bounds.height()*scale):
                screen = candidate
                break
    bounds = screen.geometry()
    work = screen.availableGeometry()
    scale = screen.devicePixelRatio()
    size = round(104/scale)
    if valid:
        x = bounds.x() + round((rect.left-bounds.x() + (rect.right-rect.left)*0.7)/scale)
        y = bounds.y() + round((rect.top-bounds.y())/scale)
        if y >= work.top()+size:
            return QPoint(max(work.left(), min(x-size//2, work.right()-size)), y-round(90/scale)), size
    # Use the edge of the taskbar facing the work area, including vertical bars.
    x = work.left()+round(work.width()*0.68)
    y = work.bottom()-round(90/scale)
    if work.top() > bounds.top():
        y = work.top()
    elif work.left() > bounds.left():
        x = work.left()
    elif work.right() < bounds.right():
        x = work.right()-size
    return QPoint(x, y), size


SKINS = {
    'kitten': 'Рыжий',
    'gray': 'Серый',
    'black': 'Чёрный',
    'white': 'Белый',
    'chocolate': 'Шоколадный',
    'lilac': 'Сиреневый',
}


def startup_command():
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    return f'"{pythonw}" "{Path(__file__).resolve()}"'


def startup_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            command, _ = winreg.QueryValueEx(key, RUN_NAME)
    except FileNotFoundError:
        return False
    return command == startup_command()


def set_startup(enabled):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass


class SettingsDialog(QDialog):
    def __init__(self, cat):
        super().__init__()
        self.setWindowTitle('Настройки котёнка')
        self.setWindowIcon(cat.windowIcon())
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setStyleSheet("""
            QDialog { background: #fff7ec; color: #482838; font: 11pt "Segoe UI"; }
            QLabel, QCheckBox { color: #482838; }
            QLineEdit, QToolButton, QPushButton {
                color: #482838; background: white; border: 1px solid #e6d2c4;
                border-radius: 9px; padding: 8px;
            }
            QToolButton:hover, QPushButton:hover { background: #ffecd7; }
            QToolButton:checked, QLineEdit:focus {
                border: 2px solid #da733a; padding: 7px; background: #ffebcf;
            }
            QPushButton { min-width: 90px; }
            QPushButton:default { background: #a94220; color: white; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)
        layout.addWidget(QLabel('Имя'))
        self.name = QLineEdit(cat.name)
        self.name.setMaxLength(32)
        self.name.setPlaceholderText('Котёнок')
        layout.addWidget(self.name)
        layout.addWidget(QLabel('Окрас'))
        grid = QGridLayout()
        self.buttons = QButtonGroup(self)
        self.skins = {}
        self.outfit_atlas = cat.outfit_atlas
        for index, (key, title) in enumerate(SKINS.items()):
            button = QToolButton()
            button.setText(title)
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(78, 78))
            button.setCheckable(True)
            self.buttons.addButton(button)
            self.skins[button] = key
            button.setChecked(key == cat.skin)
            button.setFixedSize(134, 120)
            grid.addWidget(button, index//3, index%3)
        layout.addLayout(grid)
        self.hat = QCheckBox('Новогодняя шапочка')
        self.hat.setChecked(cat.hat)
        self.hat.toggled.connect(self.update_previews)
        self.update_previews(cat.hat)
        layout.addWidget(self.hat)
        self.auto_run = QCheckBox('Самостоятельно гулять и бегать по экрану')
        self.auto_run.setChecked(cat.auto_run)
        layout.addWidget(self.auto_run)
        self.startup = QCheckBox('Запускать при входе в Windows')
        self.startup.setChecked(startup_enabled())
        layout.addWidget(self.startup)
        actions = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        actions.button(QDialogButtonBox.Save).setText('Сохранить')
        actions.button(QDialogButtonBox.Cancel).setText('Отмена')
        actions.accepted.connect(self.accept)
        actions.rejected.connect(self.reject)
        layout.addWidget(actions)
        self.name.selectAll()

    def update_previews(self, hat):
        for button, key in self.skins.items():
            atlas = self.outfit_atlas(key, hat)
            button.setIcon(QIcon(atlas.copy(0, 104, 52, 52)))

    def accept(self):
        try:
            if self.startup.isChecked() != startup_enabled():
                set_startup(self.startup.isChecked())
        except OSError as error:
            QMessageBox.warning(self, 'Автозапуск', f'Не удалось изменить автозапуск Windows.\n{error}')
            return
        super().accept()


class Kitten(QWidget):
    def __init__(self, settings=None):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint |
                         Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.NoFocus)
        self.settings = settings if settings is not None else QSettings('CatPet', 'CatPet')
        self.atlases = {key: QPixmap(str(Path(__file__).with_name(key+'.png'))) for key in SKINS}
        self.name = self.settings.value('name', 'Котёнок')
        self.skin = self.settings.value('skin', 'kitten')
        if self.skin not in SKINS:
            self.skin = 'kitten'
        self.auto_run = self.settings.value('autoRun', True, type=bool)
        self.hat = self.settings.value('santaHat', True, type=bool)
        self.dialog = None
        self.started = monotonic()
        self.next_trip = self.started + uniform(6, 14)
        self.next_play = self.started + uniform(5, 12)
        self.pinned = None
        self.gait = None
        self.apply_skin()
        self.sprite = self.frames[0][0]
        saved = self.settings.value('pinned')
        if isinstance(saved, QPoint):
            self.pin(saved, save=False)
        else:
            self.home, self.size_px = perch(int(self.winId()))
            self.resize(self.size_px, self.size_px)
            self.move(self.home)
        self.last_key = self.last_stroke = self.last_jump = -100.
        self.last_motion = -100.
        self.ready_since = None
        self.last_tick = self.started
        self.sleepiness = 0.
        self.forced_sleep = False
        self.napping = False
        self.reaction = ''
        self.until = 0.
        self.press = None
        self.dragging = False
        self.previous = QCursor.pos()
        self.stroke_direction = 0
        self.stroke_length = self.strokes = 0
        self.menu = QMenu(self)
        self.menu_name = self.menu.addAction(self.name.replace('&', '&&'))
        self.menu_name.setEnabled(False)
        self.add_actions(self.menu)
        self.menu.addAction('Спрятать', self.hide)
        self.menu.addAction('Выйти', QApplication.quit)
        self.tray = QSystemTrayIcon(self.windowIcon(), self)
        self.tray.setToolTip(self.name)
        self.tray_menu = QMenu(self)
        self.tray_name = self.tray_menu.addAction(self.name.replace('&', '&&'))
        self.tray_name.setEnabled(False)
        self.tray_menu.addAction('Показать', self.restore)
        self.add_actions(self.tray_menu)
        self.tray_menu.addAction('Выйти', QApplication.quit)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.tray_clicked)
        self.tray.show()
        listen_for_typing(int(self.winId()))
        self.bubble = QWidget(None, self.windowFlags() | Qt.WindowTransparentForInput)
        self.bubble.setAttribute(Qt.WA_TranslucentBackground)
        self.bubble.setAttribute(Qt.WA_ShowWithoutActivating)
        self.bubble.resize(44, 36)
        self.bubble.paintEvent = self.draw_bubble
        self.symbol = ''
        QApplication.instance().aboutToQuit.connect(self.tray.hide)
        QApplication.instance().aboutToQuit.connect(self.bubble.close)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)

    def add_actions(self, menu):
        menu.addAction('Погулять', self.walk)
        menu.addAction('Побегать', self.run)
        menu.addAction('На край окна', self.follow_window)
        menu.addAction('Настройки…', self.configure)
        menu.addSeparator()
        menu.addAction('Уложить спать', self.sleep)

    def outfit_atlas(self, key, hat):
        atlas = self.atlases[key]
        height = atlas.height()//2
        return atlas.copy(0, height if hat else 0, atlas.width(), height)

    def apply_skin(self):
        atlas = self.outfit_atlas(self.skin, self.hat)
        if atlas.isNull():
            raise RuntimeError(f'Не найден {self.skin}.png')
        self.frames = [[atlas.copy(i*52, row*52, 52, 52) for i in range(8)]
                       for row in range(atlas.height()//52)]
        self.motion_frames = {}
        for index, gait in enumerate(GAITS):
            for direction, facing in enumerate(('left', 'down', 'up')):
                self.motion_frames[gait+'_'+facing] = self.frames[19+index*3+direction]
            self.motion_frames[gait+'_right'] = [
                sprite.transformed(QTransform().scale(-1, 1))
                for sprite in self.motion_frames[gait+'_left']
            ]
        self.motion_frames['swat_left'] = self.frames[25]
        self.motion_frames['swat_right'] = [
            sprite.transformed(QTransform().scale(-1, 1)) for sprite in self.frames[25]
        ]
        self.setWindowIcon(QIcon(self.frames[2][0]))
        self.setWindowTitle(self.name)

    def configure(self):
        if self.dialog is not None:
            self.dialog.activateWindow()
            return
        self.dialog = SettingsDialog(self)
        self.dialog.finished.connect(self.finish_settings)
        self.dialog.show()
        self.dialog.activateWindow()

    def finish_settings(self, result):
        dialog = self.dialog
        self.dialog = None
        if result == QDialog.Accepted:
            self.name = dialog.name.text().strip() or 'Котёнок'
            self.skin = dialog.skins[dialog.buttons.checkedButton()]
            self.auto_run = dialog.auto_run.isChecked()
            self.hat = dialog.hat.isChecked()
            self.settings.setValue('name', self.name)
            self.settings.setValue('skin', self.skin)
            self.settings.setValue('autoRun', self.auto_run)
            self.settings.setValue('santaHat', self.hat)
            self.settings.sync()
            self.apply_skin()
            self.tray.setIcon(self.windowIcon())
            self.tray.setToolTip(self.name)
            self.menu_name.setText(self.name.replace('&', '&&'))
            self.tray_name.setText(self.name.replace('&', '&&'))
            self.next_trip = monotonic()+uniform(6, 14)
        dialog.deleteLater()

    def follow_window(self):
        self.settings.remove('pinned')
        self.settings.sync()
        self.pinned = None
        self.gait = None
        self.react('', 0)
        self.next_trip = monotonic()+uniform(12, 24)
        self.restore()

    def pin(self, point, *, save=True):
        self.gait = None
        screen = QApplication.screenAt(point) or QApplication.primaryScreen()
        bounds = screen.availableGeometry()
        size = round(104/screen.devicePixelRatio())
        self.pinned = QPoint(max(bounds.left(), min(point.x(), bounds.right()-size+1)),
                             max(bounds.top(), min(point.y(), bounds.bottom()-size+1)))
        self.home = self.pinned
        self.size_px = size
        self.resize(size, size)
        self.move(self.pinned)
        if save:
            self.settings.setValue('pinned', self.pinned)
            self.settings.sync()

    def start_jump(self, distance):
        # The landing point and arc must fit the screen of the current perch.
        self.jump_start = QPoint(self.home)
        area = self.screen().availableGeometry()
        area.adjust(0, 0, 1-self.width(), 1-self.height())
        target = self.jump_start + distance*0.68
        self.jump_target = QPoint(max(area.left(), min(target.x(), area.right())),
                                  max(area.top(), min(target.y(), area.bottom())))
        self.jump_top = area.top()
        self.react('jump', 2.1)

    def jump_position(self, now):
        remaining = self.until-now
        if remaining <= 1.3:
            return self.home + (self.jump_target-self.home)*min(1., remaining/0.55), 'alert'
        progress = min(1., (2.1-remaining)/0.55)
        position = self.jump_start + (self.jump_target-self.jump_start)*progress
        rise = round(110*progress*(1-progress))
        position.setY(max(self.jump_top, position.y()-rise))
        return position, 'jump' if progress < 1 else 'alert'

    def walk(self):
        self.start_trip('walk')

    def run(self):
        self.start_trip('run')

    def start_trip(self, gait):
        if not self.isVisible():
            self.show()
        self.react('', 0)
        self.gait = gait
        self.walk_position = QPointF(self.pos())
        self.heading = uniform(-pi, pi)
        self.turn_rate = 0.
        self.speed = 0.
        self.walk_time = uniform(6, 14)
        self.decision_in = uniform(1.2, 2.8)
        self.pause_time = 0.
        self.run_time = uniform(1.5, 3.5) if gait == 'run' else 0.

    def start_play(self, now):
        self.gait = 'play'
        self.walk_position = QPointF(self.pos())
        self.play_deadline = now + 6
        self.next_play = now + uniform(28, 50)
        self.swat_started = None
        self.swats_left = 2
        self.ready_since = None

    def finish_play(self, now):
        self.pin(self.pos())
        self.next_trip = now + uniform(5, 12)
        self.last_jump = now

    def play(self, now, elapsed, cursor):
        offset = cursor-self.geometry().center()
        distance = hypot(offset.x(), offset.y())
        if now >= self.play_deadline or QApplication.screenAt(cursor) != self.screen():
            self.finish_play(now)
            return self.home, 'alert'

        if self.swat_started is not None:
            phase = now-self.swat_started
            if phase < 0.3:
                return self.pos(), 'crouch'
            if phase < 0.94:
                return self.pos(), self.swat_pose
            self.swats_left -= 1
            self.swat_started = None
            if not self.swats_left:
                self.finish_play(now)
                return self.home, 'alert'
            return self.pos(), 'alert'

        if distance <= 72:
            self.swat_started = now
            self.swat_pose = 'swat_left' if offset.x() < 0 else 'swat_right'
            return self.pos(), 'crouch'

        # Follow the live pointer, leaving space for the user to click.
        speed = min(265, (distance-65)*3)
        step = QPointF(offset)*min(1., speed*elapsed/distance)
        position = self.walk_position + step
        area = self.screen().availableGeometry()
        area.adjust(0, 0, 1-self.width(), 1-self.height())
        position.setX(max(area.left(), min(position.x(), area.right())))
        position.setY(max(area.top(), min(position.y(), area.bottom())))
        self.walk_position = position
        gait = 'run' if speed > 145 else 'walk'
        return position.toPoint(), self.motion_pose(gait, step)

    def motion_pose(self, gait, step):
        if abs(step.x()) < abs(step.y())*0.45:
            facing = 'up' if step.y() < 0 else 'down'
        else:
            facing = 'left' if step.x() < 0 else 'right'
        return gait+'_'+facing

    def travel(self, elapsed, cursor, delta):
        # A pause freezes the walk clock. The kitten can watch the mouse before moving on.
        if self.pause_time > 0:
            self.pause_time -= elapsed
            return self.pos(), 'alert'

        self.walk_time -= elapsed
        if self.walk_time <= 0:
            self.pin(self.pos())
            self.react('drowsy', 0.7)
            self.napping = True
            self.sleepiness = 1.
            self.next_trip = monotonic() + uniform(20, 45)
            return self.home, 'drowsy'

        self.decision_in -= elapsed
        self.run_time = max(0., self.run_time-elapsed)
        self.gait = 'run' if self.run_time else 'walk'
        if self.decision_in <= 0:
            self.decision_in = uniform(1.2, 3.2)
            self.turn_rate = uniform(-1.3, 1.3)
            action = uniform(0, 1)
            if self.gait == 'walk' and action < 0.2:
                self.run_time = uniform(0.6, 1.5)
            elif self.gait == 'walk' and action < 0.55:
                self.pause_time = uniform(0.6, 1.7)
                self.speed = 0.
                return self.pos(), 'alert'

        to_mouse = cursor-self.geometry().center()
        if delta.manhattanLength() > 2 and hypot(to_mouse.x(), to_mouse.y()) < 125:
            self.pause_time = uniform(0.7, 1.5)
            self.decision_in = uniform(1.5, 2.8)
            self.speed = 0.
            self.run_time = 0.
            self.heading += pi/2
            return self.pos(), 'alert'

        self.heading += self.turn_rate*elapsed
        speed = (255 if self.gait == 'run' else 82)*min(1., self.walk_time/0.8)
        self.speed += (speed-self.speed)*min(1., elapsed*5)
        step = QPointF(cos(self.heading), sin(self.heading))*self.speed*elapsed
        position = self.walk_position + step
        area = self.screen().availableGeometry()
        area.adjust(0, 0, 1-self.width(), 1-self.height())
        if position.x() < area.left() or position.x() > area.right():
            self.heading = pi-self.heading
            position.setX(max(area.left(), min(position.x(), area.right())))
            self.turn_rate *= -1
        if position.y() < area.top() or position.y() > area.bottom():
            self.heading = -self.heading
            position.setY(max(area.top(), min(position.y(), area.bottom())))
            self.turn_rate *= -1
        self.walk_position = position
        return position.toPoint(), self.motion_pose(self.gait, step)

    def animate(self, pose, t, gaze=(0, 0)):
        rate = {'idle': 0.26, 'sleep': 0.36, 'drag': 0.09, 'wash': 0.11}.get(pose, 0.14)
        if pose in self.motion_frames:
            rate = 0.065 if pose.startswith('run') else 0.12
            if pose.startswith('swat'):
                rate = 0.08
                t = monotonic()-self.swat_started-0.3
            frames = self.motion_frames[pose]
        else:
            row = POSES.index(pose)
            if pose == 'alert' and gaze != (0, 0):
                index = (gaze[1]+1)*3 + gaze[0]+1
                row = 11 + index - (index > 4)
            frames = self.frames[row]
        # Hold a single frame during typing to avoid repainting the overlay on every key.
        typing = monotonic()-self.last_key < 0.85
        frame = 0 if typing and pose in ('drowsy', 'blink', 'sleep') else int(t/rate) % 8
        sprite = frames[frame]
        if self.sprite != sprite:
            self.sprite = sprite
            self.update()

    def nativeEvent(self, event_type, message):
        msg = w.MSG.from_address(int(message))
        if msg.message == 0x00FF:
            self.last_key = monotonic()
        return False, 0

    def tray_clicked(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.restore()

    def restore(self):
        self.show()
        self.tick()

    def hideEvent(self, event):
        self.bubble.hide()
        self.gait = None
        self.reaction = ''
        self.press = None
        self.dragging = False
        super().hideEvent(event)

    def sleep(self):
        if self.gait == 'play':
            self.finish_play(monotonic())
        self.reaction = ''
        self.napping = False
        self.forced_sleep = True
        self.sleepiness = 1.
        self.restore()

    def react(self, reaction, seconds):
        if self.gait == 'play':
            self.finish_play(monotonic())
        if self.napping:
            self.next_trip = monotonic()+uniform(12, 24)
        self.napping = False
        self.reaction = reaction
        self.until = monotonic() + seconds
        self.forced_sleep = False
        self.sleepiness = 0.
        self.last_key = -100.

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.menu.popup(event.globalPosition().toPoint())
        elif event.button() == Qt.LeftButton:
            self.press = event.globalPosition().toPoint()
            self.grip = event.position().toPoint()
            self.dragging = False

    def mouseMoveEvent(self, event):
        position = event.globalPosition().toPoint()
        if self.press is not None:
            self.drag_to(position)

    def drag_to(self, position):
        if (position-self.press).manhattanLength() >= QApplication.startDragDistance():
            self.dragging = True
        if self.dragging:
            self.move(position-self.grip)
            self.animate('drag', monotonic())

    def stroke(self, delta, now):
        if not delta.x() or self.sleepiness >= 1:
            return
        if now-self.last_stroke > 0.65:
            self.strokes = self.stroke_length = self.stroke_direction = 0
        self.last_stroke = now
        sign = direction(delta.x(), 0)
        if sign != self.stroke_direction:
            self.stroke_direction = sign
            self.stroke_length = 0
        if self.stroke_length < 0:
            return
        self.stroke_length += abs(delta.x())
        if self.stroke_length >= self.width()*0.22:
            self.strokes += 1
            self.stroke_length = -1
            if self.strokes >= 3:
                self.react('pet', 2.4)
                self.strokes = 0

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton or self.press is None:
            return
        if self.dragging:
            self.pin(self.pos())
            self.react('alert', 1.2)
            self.next_trip = monotonic()+uniform(12, 24)
        else:
            self.react('wash' if self.reaction != 'wash' else 'look', 2.8)
        self.press = None
        self.dragging = False

    def tick(self):
        now = monotonic()
        elapsed = min(0.2, now-self.last_tick)
        self.last_tick = now
        t = now-self.started
        cursor = QCursor.pos()
        delta = cursor-self.previous
        self.previous = cursor
        if self.menu.isVisible() or self.tray_menu.isVisible() or self.dialog is not None:
            return
        if self.reaction and now >= self.until:
            self.reaction = ''
        if self.pinned is None and not self.gait:
            self.home, self.size_px = perch(int(self.winId()))
        if self.press is not None:
            self.bubble.hide()
            self.drag_to(cursor)
            return
        if self.width() != self.size_px:
            self.resize(self.size_px, self.size_px)
        if self.gait == 'play' and (not self.auto_run or now-self.last_key < 0.85):
            self.finish_play(now)
        local = self.mapFromGlobal(cursor)
        if self.rect().contains(local) and self.isVisible():
            pixel = self.sprite.toImage().pixelColor(local.x()*52//self.width(), local.y()*52//self.height())
            if pixel.alpha():
                self.stroke(delta, now)
        if not self.reaction and not self.forced_sleep and not self.napping:
            if now-self.last_key < 0.85:
                self.sleepiness = min(1., self.sleepiness+elapsed/2.5)
            elif now-self.last_key > 2.5:
                self.sleepiness = max(0., self.sleepiness-elapsed/1.5)

        center = self.geometry().center() if self.gait else self.home+self.rect().center()
        distance = cursor-center
        nearby = distance.x()**2 + distance.y()**2 < 165**2
        if nearby and delta.manhattanLength() > 2:
            self.last_motion = now
        gaze = (direction(distance.x(), 12), direction(distance.y(), 12))
        pose = 'blink' if t % 4 < 0.16 else 'idle'
        position = self.pos() if self.gait else self.home
        if (self.auto_run and self.isVisible() and now >= self.next_play
                and not self.reaction and not self.forced_sleep and not self.sleepiness
                and self.gait != 'play' and now-self.last_key > 2.5
                and 165 < hypot(distance.x(), distance.y()) < 1150
                and QApplication.screenAt(cursor) == self.screen()):
            self.start_play(now)
        if (self.auto_run and self.isVisible() and now >= self.next_trip and not nearby
                and not self.gait and not self.reaction and not self.forced_sleep
                and (not self.sleepiness or self.napping and now-self.last_key > 2.5)):
            self.start_trip('walk')
            return
        if self.reaction == 'jump':
            position, pose = self.jump_position(now)
        elif self.reaction:
            pose = self.reaction
        elif self.sleepiness >= 1:
            pose = 'sleep'
        elif self.sleepiness > 0.18:
            pose = 'drowsy' if self.sleepiness < 0.62 else 'blink'
        elif self.gait == 'play':
            position, pose = self.play(now, elapsed, cursor)
        elif self.gait:
            position, pose = self.travel(elapsed, cursor, delta)
        elif nearby:
            pose = 'alert'
            if now-self.last_motion < 1.0 and now-self.last_jump > 4:
                if self.ready_since is None:
                    self.ready_since = now
                if now-self.ready_since > 0.25:
                    pose = 'crouch'
                if now-self.ready_since > 0.75 and distance.manhattanLength() > 60:
                    self.last_jump = now
                    self.start_jump(distance)
                    self.ready_since = None
        if not nearby or self.gait or self.reaction or self.sleepiness > 0.18 or now-self.last_motion >= 1:
            self.ready_since = None
        if position != self.pos():
            self.move(position)
        self.animate(pose, t, gaze)
        self.show_symbol(pose, t)

    def show_symbol(self, pose, t):
        if pose not in ('pet','sleep') or not self.isVisible():
            self.bubble.hide()
            return
        changed = self.symbol != pose
        self.symbol = pose
        point = self.pos() + QPoint(self.width()//2-20, -32)
        if pose == 'sleep':
            drift = 0 if monotonic()-self.last_key < 0.85 else round(4*sin(t*2))
            point += QPoint(12, drift)
        if point.y() < self.screen().geometry().top():
            point.setY(self.y()+2)
            point.setX(self.x()-38)
        if point != self.bubble.pos():
            self.bubble.move(point)
        if not self.bubble.isVisible():
            self.bubble.show()
        elif changed:
            self.bubble.update()

    def draw_bubble(self, event):
        painter = QPainter(self.bubble)
        painter.scale(2, 2)
        if self.symbol == 'pet':
            pattern = ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...']
            color = '#ff5975'
        else:
            pattern = ['.......#####', '..........#.', '.........#..', '........#...', '.......#####',
                       '............', '.###........', '..#.........', '.###........']
            color = '#fff5d5'
        points = [(x+4, y+3) for y,row in enumerate(pattern) for x,pixel in enumerate(row) if pixel == '#']
        for x,y in points:
            painter.fillRect(x-1,y-1,3,3,'#482838')
        for x,y in points:
            painter.fillRect(x,y,1,1,color)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawPixmap(self.rect(), self.sprite)


if __name__ == '__main__':
    app = QApplication([])
    app.setApplicationName('CatPet')
    data_dir = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
    data_dir.mkdir(parents=True, exist_ok=True)
    instance = QLockFile(str(data_dir / 'catpet.lock'))
    if not instance.tryLock(0):
        sys.exit(0)
    app.setQuitOnLastWindowClosed(False)
    cat = Kitten()
    cat.show()
    app.exec()
