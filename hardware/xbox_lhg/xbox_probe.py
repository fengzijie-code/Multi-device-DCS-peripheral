"""简单手柄探测器：列出设备信息，实时显示按下的按钮/ hats / 轴（pygame-ce）。"""
import sys
import pygame

def main():
    pygame.init()
    pygame.joystick.init()
    n = pygame.joystick.get_count()
    print(f"检测到 {n} 个手柄设备")
    joys = []
    for i in range(n):
        j = pygame.joystick.Joystick(i)
        print(f"[{i}] {j.get_name()}  buttons={j.get_numbuttons()} axes={j.get_numaxes()} hats={j.get_numhats()}")
        joys.append(j)
    if not joys:
        print("没有手柄")
        return
    print("按任意键查看编号；Ctrl+C 退出。")
    pygame.event.set_allowed([pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP, pygame.JOYHATMOTION, pygame.JOYAXISMOTION])
    last_axes = None
    while True:
        for e in pygame.event.get():
            if e.type == pygame.JOYBUTTONDOWN:
                print(f"  [{e.joy}] BUTTON DOWN #{e.button} ({joys[e.joy].get_name()})")
            elif e.type == pygame.JOYBUTTONUP:
                pass
            elif e.type == pygame.JOYHATMOTION:
                print(f"  [{e.joy}] HAT {e.hat} = {e.value}")
            elif e.type == pygame.JOYAXISMOTION:
                axes = tuple(round(joys[e.joy].get_axis(a), 2) for a in range(joys[e.joy].get_numaxes()))
                if axes != last_axes:
                    last_axes = axes
                    print(f"  [{e.joy}] axes = {axes}")
        pygame.event.pump()
        pygame.time.wait(10)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
