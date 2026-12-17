# -*- coding: utf-8 -*-
"""Séance S16 : escalade des alertes critiques et groupes d'utilisateurs."""
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install', 'predimaint')
class TestPredimaintS16(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env['maintenance.equipment.category'].create({'name': 'Catégorie S16'})
        cls.env['predimaint.sensor.threshold'].create({
            'category_id': cls.category.id, 'measure_type': 'temperature',
            'alert_threshold': 60.0, 'critical_threshold': 75.0, 'unit': '°C'})
        cls.manager = new_test_user(cls.env, login='s16_resp', name='Responsable S16',
                                    groups='predimaint.group_predimaint_manager')
        cls.tech_a = new_test_user(cls.env, login='s16_tech_a', name='Technicien A',
                                   groups='predimaint.group_predimaint_technician')
        cls.tech_b = new_test_user(cls.env, login='s16_tech_b', name='Technicien B',
                                   groups='predimaint.group_predimaint_technician')
        cls.director = new_test_user(cls.env, login='s16_dir', name='Direction S16',
                                     groups='predimaint.group_predimaint_direction')
        cls.api_user = new_test_user(cls.env, login='s16_api', name='Connecteur S16',
                                     groups='predimaint.group_predimaint_api')
        cls.employee = new_test_user(cls.env, login='s16_emp', name='Opérateur S16',
                                     groups='base.group_user')
        cls.team_a = cls.env['maintenance.team'].create({
            'name': 'Équipe A', 'member_ids': [(6, 0, (cls.tech_a | cls.manager).ids)]})
        cls.team_b = cls.env['maintenance.team'].create({
            'name': 'Équipe B', 'member_ids': [(6, 0, cls.tech_b.ids)]})
        Equipment = cls.env['maintenance.equipment']
        cls.eq_a = Equipment.create({'name': 'Machine A', 'sensor_ref': 'S16-A',
                                     'category_id': cls.category.id,
                                     'maintenance_team_id': cls.team_a.id})
        cls.eq_b = Equipment.create({'name': 'Machine B', 'sensor_ref': 'S16-B',
                                     'category_id': cls.category.id,
                                     'maintenance_team_id': cls.team_b.id})
        Alert = cls.env['predimaint.alert']
        cls.alert_a = Alert.browse(Alert.create_from_api(
            {'sensor_ref': 'S16-A', 'measure_type': 'temperature', 'value': 65.0})['alert_id'])
        cls.alert_b = Alert.browse(Alert.create_from_api(
            {'sensor_ref': 'S16-B', 'measure_type': 'temperature', 'value': 66.0})['alert_id'])

    def _critical(self, ref, hours_ago):
        Alert = self.env['predimaint.alert']
        date = fields.Datetime.now() - timedelta(hours=hours_ago)
        return Alert.browse(Alert.create_from_api({
            'sensor_ref': ref, 'measure_type': 'temperature', 'value': 80.0,
            'alert_date': fields.Datetime.to_string(date)})['alert_id'])

    # ---------------------------------------------------------------- escalade
    def test_escalation_old_critical_alert(self):
        """Critique non traitée depuis 3 h : activité pour le responsable + message."""
        alert = self._critical('S16-A', 3)
        self.env['predimaint.alert']._cron_escalate_critical_alerts()
        self.assertTrue(alert.escalated)
        self.assertTrue(alert.escalation_date)
        self.assertEqual(alert.activity_ids.user_id, self.manager)
        self.assertIn('Escalade', alert.message_ids[0].body)
        self.assertIn(self.tech_a.partner_id, alert.message_ids[0].partner_ids)

    def test_no_escalation_before_delay(self):
        alert = self._critical('S16-A', 1)
        self.env['predimaint.alert']._cron_escalate_critical_alerts()
        self.assertFalse(alert.escalated)
        self.assertFalse(alert.activity_ids)

    def test_no_escalation_for_treated_or_surveillance(self):
        treated = self._critical('S16-B', 5)
        treated.action_false_alarm()
        old_surv = self.alert_a
        old_surv.alert_date = fields.Datetime.now() - timedelta(hours=5)
        self.env['predimaint.alert']._cron_escalate_critical_alerts()
        self.assertFalse(treated.escalated)
        self.assertFalse(old_surv.escalated)

    def test_escalation_only_once(self):
        alert = self._critical('S16-A', 3)
        Alert = self.env['predimaint.alert']
        Alert._cron_escalate_critical_alerts()
        Alert._cron_escalate_critical_alerts()
        self.assertEqual(len(alert.activity_ids), 1)

    def test_escalation_delay_parameter(self):
        self.env['ir.config_parameter'].sudo().set_param('predimaint.escalation_delay_hours', '0.5')
        alert = self._critical('S16-A', 1)
        self.env['predimaint.alert']._cron_escalate_critical_alerts()
        self.assertTrue(alert.escalated)

    def test_cron_exists(self):
        cron = self.env.ref('predimaint.ir_cron_escalate_critical_alerts')
        self.assertTrue(cron.active)
        self.assertEqual((cron.interval_number, cron.interval_type), (15, 'minutes'))

    # ---------------------------------------------------------------- sécurité
    def test_technician_sees_only_his_team(self):
        visible = self.env['predimaint.alert'].with_user(self.tech_a).search(
            [('id', 'in', (self.alert_a | self.alert_b).ids)])
        self.assertEqual(visible, self.alert_a)

    def test_technician_cannot_decide(self):
        with self.assertRaises(AccessError):
            self.alert_a.with_user(self.tech_a).action_false_alarm()

    def test_manager_sees_all_and_decides(self):
        Alert = self.env['predimaint.alert'].with_user(self.manager)
        self.assertEqual(len(Alert.search([('id', 'in', (self.alert_a | self.alert_b).ids)])), 2)
        self.alert_b.with_user(self.manager).action_false_alarm()
        self.assertEqual(self.alert_b.state, 'false_alarm')

    def test_direction_reads_all_but_cannot_write(self):
        Alert = self.env['predimaint.alert'].with_user(self.director)
        self.assertEqual(len(Alert.search([('id', 'in', (self.alert_a | self.alert_b).ids)])), 2)
        with self.assertRaises(AccessError):
            self.alert_a.with_user(self.director).write({'state': 'done'})

    def test_api_user_creates_alert_and_request(self):
        res = self.env['predimaint.alert'].with_user(self.api_user).create_from_api(
            {'sensor_ref': 'S16-B', 'measure_type': 'temperature', 'value': 90.0})
        self.assertEqual(res['severity'], 'critique')
        self.assertTrue(res['request_created'])
        with self.assertRaises(AccessError):
            self.alert_a.with_user(self.api_user).unlink()

    def test_employee_without_group_has_no_access(self):
        with self.assertRaises(AccessError):
            self.env['predimaint.alert'].with_user(self.employee).search([])
        with self.assertRaises(AccessError):
            self.env['predimaint.sensor.threshold'].with_user(self.employee).create({
                'category_id': self.category.id, 'measure_type': 'vibration',
                'alert_threshold': 1.0, 'critical_threshold': 2.0})

    def test_technician_cannot_change_thresholds(self):
        threshold = self.env['predimaint.sensor.threshold'].search(
            [('category_id', '=', self.category.id)], limit=1)
        with self.assertRaises(AccessError):
            threshold.with_user(self.tech_a).write({'alert_threshold': 1.0})
