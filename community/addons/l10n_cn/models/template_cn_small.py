# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models, _
from odoo.addons.account.models.chart_template import template


class AccountChartTemplate(models.AbstractModel):
    _inherit = 'account.chart.template'

    @template('cn_small')
    def _get_cn_small_template_data(self):
        return {
            'name': _('小型微利企业会计科目表'),
            'code_digits': 4,
            'use_storno_accounting': True,
            'cash_account_code_prefix': '1001',
            'bank_account_code_prefix': '1002',
            'transfer_account_code_prefix': '1012',
            'property_account_receivable_id': 'account_1122',
            'property_account_payable_id': 'account_2202',
            'property_account_income_categ_id': 'account_6001',
            'property_account_expense_categ_id': 'account_6401',
            'property_account_downpayment_categ_id': 'account_1123',
            'property_account_prepay_categ_id': 'account_1123',
            'property_tax_receivable_account_id': 'account_2221_1_5',
            'property_tax_payable_account_id': 'account_2221_1_1',
            'property_stock_account_input_categ_id': 'account_1401',
            'property_stock_account_output_categ_id': 'account_1406',
            'property_stock_valuation_account_id': 'account_1405_01',
            'property_stock_account_production_cost_id': 'account_5001',
        }

    @template('cn_small', 'res.company')
    def _get_cn_small_res_company(self):
        return {
            self.env.company.id: {
                'account_fiscal_country_id': 'base.cn',
                'cash_account_code_prefix': '1001',
                'bank_account_code_prefix': '1002',
                'transfer_account_code_prefix': '1012',
                'account_default_pos_receivable_account_id': 'account_1122',
                'account_sale_tax_id': 'l10n_cn_sale_included_13',
                'account_purchase_tax_id': 'l10n_cn_purchase_included_13',
                'income_currency_exchange_account_id': 'account_6061_01',
                'expense_currency_exchange_account_id': 'account_6061_02',
                'default_pos_receivable_account_id': 'account_1122',
                'account_journal_suspense_account_id': 'account_1002_07',
                'account_journal_payment_debit_account_id': 'account_1002_08',
                'account_journal_payment_credit_account_id': 'account_1002_09',
                'deferred_expense_account_id': 'account_1801',
                'deferred_revenue_account_id': 'account_2401',
                'default_cash_difference_income_account_id': 'account_6603',
                'default_cash_difference_expense_account_id': 'account_6603',
            },
        }

    @template('cn_small', 'account.journal')
    def _get_cn_small_account_journal(self):
        return {
            'cash': {
                'name': _('Cash on Hand'),
                'code': 'CASH',
                'type': 'cash',
                'default_account_id': 'account_1001'
            },
            'bank': {
                'name': _('Bank'),
                'code': 'BANK',
                'type': 'bank',
                'default_account_id': 'account_1002_01',
            },
        }
