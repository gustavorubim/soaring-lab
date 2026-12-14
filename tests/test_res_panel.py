"""Check OBJ8 LCD visibility and RES command bindings without a simulator."""
import unittest
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]/'aircraft'/'JS3'

def visible_rows(lines, state):
    stack = [False]
    drawing = True
    rows = defaultdict(list)
    for line in lines:
        words = line.split()
        if not words:
            continue
        op = words[0]
        if op == 'ATTR_draw_disable':
            break
        if op == 'ANIM_begin':
            stack.append(stack[-1])
        if op == 'ANIM_end':
            stack.pop()
        if op in ('ANIM_hide','ANIM_show'):
            _,a,b,field = words
            if float(a)<=state[field.split('/')[-1]]<=float(b):
                stack[-1] = op == 'ANIM_hide'
        if op in ('ATTR_draw_disable','ATTR_draw_enable'):
            drawing = op == 'ATTR_draw_enable'
        if op == 'TRIS' and drawing and not stack[-1] and int(words[1])>0:
            i = int(words[1])//6-1
            row = sum(i>=j for j in (8,29,80))
            rows[row].append(i)
    assert len(stack)==2 and drawing
    return dict(rows)

class DisplayTest(unittest.TestCase):
    def setUp(self):
        self.obj=(ROOT/'JS3_RES_cockpit.obj').read_text().splitlines()

    def test_power(self):
        self.assertEqual(visible_rows(self.obj,dict(status=0,battery_percent=100,rpm=0,kw=0)),{})
        self.assertEqual(visible_rows(self.obj,dict(status=4,battery_percent=100,rpm=0,kw=0)),
                         {0:[4],1:[28],2:[29],3:[80]})
        self.assertEqual(visible_rows(self.obj,dict(status=5,battery_percent=95.1,rpm=4382,kw=35.2)),
                         {0:[5],1:[27],2:[73],3:[115]})

    def test_targets(self):
        commands=[s.split()[2] for s in self.obj if s.startswith('ATTR_manip_command ')]
        shared=['soaringlab/panel/page','soaringlab/panel/xcsoar','soaringlab/panel/drain',
                'sim/electrical/battery_1_toggle','sim/systems/avionics_toggle','soaringlab/glide/prepare',
                'sim/systems/total_energy_audio_toggle','soaringlab/lift/toggle',
                'sim/flight_controls/canopy_toggle','sim/flight_controls/glider_all_release']
        self.assertEqual(commands,['soaringlab/res/master','soaringlab/res/pylon',
                                   'soaringlab/res/source']+shared)
        knob=[line.split() for line in self.obj if line.startswith('ATTR_manip_command_knob ')]
        self.assertEqual([k[1:4] for k in knob],[['rotate_large','soaringlab/res/power_up','soaringlab/res/power_down']])
        self.assertFalse(any('sim/engines/throttle_' in line for line in self.obj))
        mesh=(ROOT/'objects/cockpit.obj').read_text()
        self.assertIn('sim/cockpit2/switches/total_energy_audio_on',mesh)
        for name in ['JS3','JS3_RES']:
            obj=(ROOT/(name+'_cockpit.obj')).read_text()
            self.assertEqual(obj.count('soaringlab/lift/indication'),21)
        for key in ('power_setting','mast_switch'):
            self.assertRegex(mesh,r'ANIM_rotate [^\n]*soaringlab/res/'+key)
        self.assertEqual([s.split()[2] for s in (ROOT/'JS3_cockpit.obj').read_text().splitlines()
                          if s.startswith('ATTR_manip_command ')],shared)
        self.assertFalse(any('soaringlab/res/' in s for s in (ROOT/'JS3_cockpit.obj').read_text().splitlines()))
