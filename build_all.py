"""Rebuild PIVM_ALL_PARTS.3mf: every printable part, one build plate per print job."""
import os
from make3mf import SLOT as S
from plates3mf import main_plates

j = os.path.join
b2, b3, b4, b5, b6, b7, b8, b9 = ('batch2_shell', 'batch3_labels', 'batch4_io_plates', 'batch5_speaker_tray',
                              'batch6_gridfinity', 'batch7_back_cover', 'batch8_frames_handles', 'batch9_fan_fuse')
PLATES = [
    ('Shell', [('PIVM shell', 'front_down', [(j(b2, 'shell__gray.stl'), 'shell', S['gray']),
                                             (j(b2, 'shell__black_wordmark.stl'), 'wordmark', S['black']),
                                             (j(b2, 'shell__orange_stripe.stl'), 'stripe', S['orange'])])]),
    ('Back cover', [('Back cover', 'front_down', [(j(b7, 'back_cover__gray.stl'), 'cover', S['gray'])])]),
    ('IO plates', [('Buttons plate', 'back_down', [(j(b4, 'buttons__plate.stl'), 'plate', S['black']), (j(b4, 'buttons__white.stl'), 'labels', S['white'])]),
                   ('Encoder plate', 'front_down', [(j(b4, 'encoder__plate.stl'), 'plate', S['black']), (j(b4, 'encoder__white.stl'), 'labels+ring', S['white'])]),
                   ('Toggles A plate', 'back_down', [(j(b4, 'togglesA__plate.stl'), 'plate', S['black']), (j(b4, 'togglesA__white.stl'), 'labels', S['white'])]),
                   ('Toggles B plate', 'back_down', [(j(b4, 'togglesB__plate.stl'), 'plate', S['black']), (j(b4, 'togglesB__white.stl'), 'labels', S['white']),
                                                      (j(b4, 'togglesB__orange.stl'), 'PWR', S['orange'])])]),
    ('Side labels', [('HANDLE WITH CARE (R)', 'negx_down', [(j(b3, 'orange_R__plate.stl'), 'plate', S['orange']), (j(b3, 'orange_R__text.stl'), 'text', S['white'])]),
                     ('Spec plate (R)', 'negx_down', [(j(b3, 'spec_R__plate.stl'), 'plate', S['white']), (j(b3, 'spec_R__text.stl'), 'text+barcode', S['black'])]),
                     ('WARNING (L)', 'posx_down', [(j(b3, 'warn_L__plate.stl'), 'plate', S['black']), (j(b3, 'warn_L__text.stl'), 'text', S['white'])]),
                     ('Serial plate (L)', 'posx_down', [(j(b3, 'serial_L__plate.stl'), 'plate', S['white']), (j(b3, 'serial_L__text.stl'), 'text+barcode', S['black'])])]),
    ('Gridfinity', [('Gridfinity insert 4x2', 'flat', [(j(b6, 'gf_insert_4x2.stl'), 'insert', S['black'])]),
                    ('Pi 4 bin 2x2', 'flat', [(j(b6, 'gf_bin_pi4_2x2.stl'), 'bin', S['black'])]),
                    ('PAM8403 bin 1x1', 'flat', [(j(b6, 'gf_bin_pam8403_1x1.stl'), 'bin', S['black'])])]),
    ('Bezel + speaker tray', [('Bezel frame', 'back_down', [(j(b8, 'bezel__black.stl'), 'frame', S['black']), (j(b8, 'bezel__white_script.stl'), 'Pivision', S['white'])]),
                              ('Speaker tray', 'flat', [(j(b5, 'speaker_tray.stl'), 'tray', S['black'])])]),
    ('Side frame L + handles', [('Side frame L', 'negx_down', [(j(b8, 'sideframe_L.stl'), 'frame', S['black'])]),
                                ('Handle L', 'negx_down', [(j(b8, 'handle_L.stl'), 'handle', S['black'])]),
                                ('Handle R', 'posx_down', [(j(b8, 'handle_R.stl'), 'handle', S['black'])])]),
    ('Side frame R + feet', [('Side frame R', 'posx_down', [(j(b8, 'sideframe_R.stl'), 'frame', S['black'])])] +
                           [('Foot %d' % i, 'flat', [(j(b8, 'foot_%d.stl' % i), 'foot', S['black'])]) for i in range(4)]),
    ('Fan guard + fuse cover', [('Fan guard', 'back_down', [(j(b9, 'fan_guard.stl'), 'guard', S['black'])]),
                                ('Fuse cover base', 'flat', [(j(b9, 'fuse_cover_base.stl'), 'base', S['black'])]),
                                ('Fuse cover lid', 'flip', [(j(b9, 'fuse_cover_lid.stl'), 'lid', S['black'])])]),
    ('Fixes: bins + handle pegs', [('Pi 4 bin 2x2 (4 standoffs)', 'flat', [(j(b6, 'gf_bin_pi4_2x2.stl'), 'bin', S['black'])]),
                                     ('PAM8403 bin 1x1 (30x30)', 'flat', [(j(b6, 'gf_bin_pam8403_1x1.stl'), 'bin', S['black'])]),
                                     ('Handle pegs x6', 'flat', [(j(b8, 'handle_pegs_x6.stl'), 'pegs', S['black'])]),
                                     ('Magnet sleeves press-fit x18', 'flat', [(j(b7, 'magnet_sleeves_press_x18.stl'), 'sleeves', S['gray'])])]),
]

if __name__ == '__main__':
    main_plates('PIVM_ALL_PARTS.3mf', 256.0, PLATES)
    from make3mf import main_multi
    P = dict(PLATES)   # keep the per-batch multicolor files in sync with the all-parts project
    for out, objs in ((j(b7, 'PIVM_back_cover_multicolor.3mf'), P['Back cover']),
                      (j(b4, 'PIVM_io_plates_multicolor.3mf'), P['IO plates']),
                      (j(b3, 'PIVM_side_labels_multicolor.3mf'), P['Side labels'])):
        main_multi(out, 256.0, objs)
