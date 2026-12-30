import io, json, sys, unittest
from contextlib import redirect_stdout, redirect_stderr
from decimal import Decimal
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from abacusforgekit import (Abacus, Column, digit_to_beads, beads_to_digit,
    parse_bead_notation, format_bead_notation, add_steps, subtract_steps,
    multiply_steps, divide_steps, main)

class TestBeads(unittest.TestCase):
    def test_digit_0(self): self.assertEqual(digit_to_beads(0),(0,0))
    def test_digit_4(self): self.assertEqual(digit_to_beads(4),(0,4))
    def test_digit_5(self): self.assertEqual(digit_to_beads(5),(1,0))
    def test_digit_9(self): self.assertEqual(digit_to_beads(9),(1,4))
    def test_digit_9_modern(self): self.assertEqual(digit_to_beads(9,1,4),(1,4))
    def test_digit_over_capacity(self):
        with self.assertRaises(ValueError): digit_to_beads(10,1,4)
    def test_beads_to_digit(self): self.assertEqual(beads_to_digit(1,3),8)
    def test_beads_noncanonical(self): self.assertEqual(beads_to_digit(2,5),15)
    def test_beads_out_of_range(self):
        with self.assertRaises(ValueError): beads_to_digit(3,0)
    def test_column(self):
        c=Column(); c.set_digit(7); self.assertEqual((c.upper_active,c.lower_active,c.digit),(1,2,7))
        self.assertTrue(c.is_canonical)

class TestAbacus(unittest.TestCase):
    def test_set_read_int(self):
        self.assertEqual(Abacus().set_value(12345).read(),"12345")
    def test_set_read_decimal(self):
        self.assertEqual(Abacus().set_value("12.30").read(),"12.3")
    def test_zero(self): self.assertEqual(Abacus().set_value(0).read(),"0")
    def test_negative(self):
        ab=Abacus().set_value("-42.5"); self.assertEqual(ab.read(),"-42.5"); self.assertTrue(ab.negative)
    def test_value_decimal_exact(self):
        self.assertEqual(Abacus(decimal_places=2).set_value("0.1").value(),Decimal("0.1"))
    def test_rounding_half_up(self):
        self.assertEqual(Abacus(decimal_places=2).set_value("1.005").read(),"1.01")
    def test_overflow(self):
        with self.assertRaises(OverflowError): Abacus(columns=4,decimal_places=1).set_value(1000)
    def test_invalid_value(self):
        with self.assertRaises(ValueError): Abacus().set_value("abc")
    def test_digits(self):
        ab=Abacus(columns=5,decimal_places=2).set_value("12.34")
        self.assertEqual(ab.digits(),[0,1,2,3,4])
    def test_bead_state_roundtrip(self):
        ab=Abacus().set_value("987.65"); ab2=Abacus().set_bead_state(ab.bead_state())
        self.assertEqual(ab2.read(),"987.65")
    def test_notation_roundtrip(self):
        ab=Abacus(columns=5,decimal_places=2).set_value("12.34")
        ab2=parse_bead_notation(ab.notation(),decimal_places=2)
        self.assertEqual(ab2.read(),"12.34")
    def test_parse_notation_trimmed(self):
        # 1:2 =7 in ones? columns=3 decimals=0 -> 7 ; with leading pad
        ab=parse_bead_notation("1:2",columns=3,decimal_places=0)
        self.assertEqual(ab.read(),"7")
    def test_parse_negative_notation(self):
        ab=parse_bead_notation("-0:1,0:2",decimal_places=0)
        self.assertEqual(ab.read(),"-12")
    def test_format_trim(self):
        ab=Abacus(columns=6,decimal_places=2).set_value("12.30")
        self.assertIn(":",format_bead_notation(ab,trim_leading=True))
        self.assertLess(len(format_bead_notation(ab,trim_leading=True)),len(ab.notation()))
    def test_render_contains_beam_and_digit(self):
        r=Abacus().set_value(5).render(); self.assertIn("═",r); self.assertIn("●",r)
    def test_modern_frame(self):
        ab=Abacus(upper_beads=1,lower_beads=4).set_value(9); self.assertEqual(ab.read(),"9")
    def test_bad_frame(self):
        with self.assertRaises(ValueError): Abacus(upper_beads=3,lower_beads=5)
    def test_clear(self):
        ab=Abacus().set_value(99).clear(); self.assertEqual(ab.read(),"0")
    def test_copy_independent(self):
        ab=Abacus().set_value(12); c=ab.copy(); c.set_value(34)
        self.assertEqual(ab.read(),"12")
    def test_normalize_noncanonical(self):
        ab=Abacus(columns=3,decimal_places=0)
        ab.set_bead_state([(0,0),(0,0),(2,5)])  # 15 in ones
        self.assertEqual(ab.value(),Decimal(15)); ab.normalize(); self.assertEqual(ab.digits(),[0,1,5])
    def test_equality(self):
        self.assertEqual(Abacus().set_value("3.5"),Decimal("3.5"))

class TestArithmetic(unittest.TestCase):
    def test_add_simple(self):
        r,s=add_steps(123,456); self.assertEqual(r,Decimal(579)); self.assertGreater(len(s),2)
    def test_add_carry(self):
        r,s=add_steps(999,1); self.assertEqual(r,Decimal(1000))
        self.assertTrue(any(x.carry for x in s))
    def test_add_decimal(self):
        r,_=add_steps("1.25","2.75"); self.assertEqual(r,Decimal("4.00"))
    def test_add_negative(self):
        r,_=add_steps(5,-8); self.assertEqual(r,Decimal(-3))
    def test_sub_simple(self):
        r,_=subtract_steps(579,456); self.assertEqual(r,Decimal(123))
    def test_sub_borrow(self):
        r,s=subtract_steps(1000,1); self.assertEqual(r,Decimal(999))
        self.assertTrue(any("借" in x.description for x in s))
    def test_sub_negative_result(self):
        r,_=subtract_steps(3,10); self.assertEqual(r,Decimal(-7))
    def test_mul_int(self):
        r,s=multiply_steps(123,45); self.assertEqual(r,Decimal(5535)); self.assertGreater(len(s),2)
    def test_mul_decimal(self):
        r,_=multiply_steps("1.5","2.4"); self.assertEqual(r,Decimal("3.60"))
    def test_mul_by_zero(self):
        r,_=multiply_steps(999,0); self.assertEqual(r,Decimal(0))
    def test_mul_negative(self):
        r,_=multiply_steps(-6,7); self.assertEqual(r,Decimal(-42))
    def test_div_exact(self):
        r,s=divide_steps(100,4); self.assertEqual(r,Decimal("25.000000"))
    def test_div_repeating_truncated(self):
        r,_=divide_steps(1,3,precision=4); self.assertEqual(r,Decimal("0.3333"))
    def test_div_decimal(self):
        r,_=divide_steps("7.5","2.5",precision=2); self.assertEqual(r,Decimal("3.00"))
    def test_div_by_zero(self):
        with self.assertRaises(ZeroDivisionError): divide_steps(1,0)
    def test_steps_have_snapshot(self):
        _,s=add_steps(12,34); self.assertTrue(s[0].snapshot); self.assertIn("═",s[-1].snapshot)
    def test_step_to_dict_json(self):
        _,s=add_steps(1,2); json.dumps([x.to_dict() for x in s],ensure_ascii=False)

class TestCLI(unittest.TestCase):
    def run_cli(self,args):
        out=io.StringIO()
        with redirect_stdout(out): code=main(args)
        return code,out.getvalue()
    def test_cli_show(self):
        code,out=self.run_cli(["show","123.45"]); self.assertEqual(code,0); self.assertIn("123.45",out)
    def test_cli_show_json(self):
        code,out=self.run_cli(["show","42","--json"])
        self.assertEqual(json.loads(out)["value"],"42")
    def test_cli_add(self):
        code,out=self.run_cli(["add","999","1"]); self.assertIn("1000",out)
    def test_cli_div_json(self):
        code,out=self.run_cli(["div","1","3","--precision","3","--json"])
        self.assertEqual(json.loads(out)["result"],"0.333")
    def test_cli_read(self):
        code,out=self.run_cli(["read","0:1,0:2","--decimals","0"]); self.assertIn("12",out)
    def test_cli_error(self):
        err=io.StringIO()
        with redirect_stderr(err): code=main(["div","1","0"])
        self.assertEqual(code,2)

if __name__=="__main__":
    unittest.main()
