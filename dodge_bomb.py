import os
import random
import math
import sys
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数：こうかとんRect or 爆弾Rect（Surfaceじゃないよ）
    戻り値：タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue, 画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate

#1.ゲームオーバー画面
def gameover(screen: pg.Surface) -> None:
    """画面を暗くし、泣いているこうかとんとGame Overを5秒間表示する。"""
    # 衝突した瞬間のゲーム画面に、半透明の黒い画面を重ねる
    shade = pg.Surface(screen.get_size())
    shade.fill((0, 0, 0))
    shade.set_alpha(180)
    screen.blit(shade, (0, 0))

    # 画面の中央に白い文字を表示する
    font = pg.font.Font(None, 90)
    text_img = font.render("Game Over", True, (255, 255, 255))
    text_rct = text_img.get_rect(center=screen.get_rect().center)
    screen.blit(text_img, text_rct)

    # 文字の左右に、泣いているこうかとんを表示する
    cry_img = pg.image.load("fig/8.png").convert_alpha()
    left_rct = cry_img.get_rect(midright=(text_rct.left - 20, text_rct.centery))
    right_rct = cry_img.get_rect(midleft=(text_rct.right + 20, text_rct.centery))
    screen.blit(cry_img, left_rct)
    screen.blit(cry_img, right_rct)
    pg.display.update()

    # 表示中でも、閉じるボタンを押せば終了できる
    clock = pg.time.Clock()
    end_time = pg.time.get_ticks() + 5000
    while pg.time.get_ticks() < end_time:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        clock.tick(30)

#2.時間とともに爆弾が拡大，加速する
def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """10段階の爆弾画像と、それぞれの段階で使う速度倍率を返す。"""
    bb_imgs = []
    bb_accs = []

    for scale in range(1, 11):
        radius = 10 * scale
        bb_img = pg.Surface((2 * radius, 2 * radius))  # 空のSurfaceの作成
        pg.draw.circle(bb_img, (255, 0, 0), (radius, radius), radius)  # 赤い円の描画
        bb_img.set_colorkey((0, 0, 0))  # 黒部分の透過
        bb_imgs.append(bb_img)
        bb_accs.append(scale)

    return bb_imgs, bb_accs

#3.飛ぶ方向に従ってこうかとん画像を切り替える
def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """移動量をキー、対応する向きのこうかとん画像を値とする辞書を返す。"""
    left_img = pg.image.load("fig/3.png").convert_alpha()
    right_img = pg.transform.flip(left_img, True, False)

    return {
        (0, 0): pg.transform.rotozoom(left_img, 0, 0.9),       # 停止
        (-5, 0): pg.transform.rotozoom(left_img, 0, 0.9),      # 左
        (+5, 0): pg.transform.rotozoom(right_img, 0, 0.9),     # 右
        (0, -5): pg.transform.rotozoom(right_img, 90, 0.9),    # 上
        (0, +5): pg.transform.rotozoom(right_img, -90, 0.9),   # 下
        (-5, -5): pg.transform.rotozoom(left_img, -45, 0.9),   # 左上
        (-5, +5): pg.transform.rotozoom(left_img, 45, 0.9),    # 左下
        (+5, -5): pg.transform.rotozoom(right_img, 45, 0.9),   # 右上
        (+5, +5): pg.transform.rotozoom(right_img, -45, 0.9),  # 右下
    }

#4.追従型爆弾
def calc_orientation(
    org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]
)-> tuple[float, float]:
    """爆弾からこうかとんに向かう速度を返す。距離が300未満なら今の速度で保つ"""
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    distance = math.hypot(dx, dy)

    #近くまで来たら向きを変えず、こうかとんがかわせるようにする
    if distance < 300:
        return current_xy
    
    #元速度(+5, +5)と同じ速さで、こうかとんの方向に進む
    speed = math.sqrt(5 ** 2 + 5 ** 2)
    return speed * dx / distance, speed *dy / distance
    
def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    #3.飛ぶ方向に従ってこうかとん画像を切り替える
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]

    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

#2.時間とともに爆弾が拡大，加速する
    bb_imgs, bb_accs = init_bb_imgs()
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()  # 爆弾Rectの取得
    bb_rct.centerx = random.randint(10, WIDTH - 10)  # 爆弾の初期横座標
    bb_rct.centery = random.randint(10, HEIGHT - 10)  # 爆弾の初期縦座標
    vx, vy = +5, +5  # 爆弾の速度

    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return
           
        screen.blit(bg_img, [0, 0]) 

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        #if key_lst[pg.K_UP]:
        #if key_lst[pg.K_DOWN]:
        #    sum_mv[1] += 5
        #if key_lst[pg.K_LEFT]:
        #    sum_mv[0] -= 5
        #if key_lst[pg.K_RIGHT]:
        #    sum_mv[0] += 5
        
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0] #横移動
                sum_mv[1] += mv[1] #縦移動量

        #3.飛ぶ方向に従ってこうかとん画像を切り替える
        kk_img = kk_imgs[tuple(sum_mv)]
        kk_rct = kk_img.get_rect(center=kk_rct.center)
        kk_rct.clamp_ip(screen.get_rect())
        
        kk_rct.move_ip(sum_mv)

        if check_bound(kk_rct) != (True, True):
            # 横か縦のどちらかがはみ出ていたら
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])  # 更新前の位置に戻す

        screen.blit(kk_img, kk_rct)

        #2.時間とともに爆弾が拡大，加速する
        # 500フレームごとに1段階上げ、最後の段階で止める
        level = min(tmr // 500, len(bb_imgs) - 1)
        bb_img = bb_imgs[level]

        # 爆弾が大きくなっても、中心位置を引き継ぐ
        bb_rct = bb_img.get_rect(center=bb_rct.center)
        bb_rct.clamp_ip(screen.get_rect())

        #4.追従型爆弾
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        bb_rct.move_ip(
            round(vx * bb_accs[level]),
            round(vy * bb_accs[level]),
        )  # 爆弾の移動

        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出ていたら
            vx *= -1  # vxの符号を反転させる
        if not tate:  # 縦方向にはみ出ていたら
            vy *= -1  # vyの符号を反転させる
        bb_rct.clamp_ip(screen.get_rect())

        screen.blit(bb_img, bb_rct)  # 爆弾の描画

        #1.ゲームオーバー画面
        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾がぶつかったら
                    print("ゲームオーバー")
                    gameover(screen)
                    return  # ゲームオーバー

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()