"""Public journal/API request plans for the T16 metadata-only draft."""

# ISSNs are checked against the returned OpenAlex source title/identifier.
JOURNALS=[
    ('Journal of Development Economics','0304-3878','en'),
    ('Journal of Environmental Economics and Management','0095-0696','en'),
    ('Journal of Public Economics','0047-2727','en'),
    ('American Journal of Agricultural Economics','0002-9092','en'),
    ('Journal of Human Resources','0022-166X','en'),
    ('Review of Economics and Statistics','0034-6535','en'),
    ('American Economic Journal: Applied Economics','1945-7782','en'),
    ('American Economic Journal: Economic Policy','1945-7731','en'),
    ('American Economic Journal: Macroeconomics','1945-7707','en'),
    ('American Economic Journal: Microeconomics','1945-7669','en'),
    ('Quarterly Journal of Economics','0033-5533','en'),
    ('American Economic Review','0002-8282','en'),
    ('Journal of Political Economy','0022-3808','en'),
    ('Review of Economic Studies','0034-6527','en'),
    ('Economic Journal','0013-0133','en'),
    ('World Development','0305-750X','en'),
    ('China Economic Review','1043-951X','en'),
    ('Journal of Comparative Economics','0147-5967','en'),
    ('Food Policy','0306-9192','en'),('Land Use Policy','0264-8377','en'),
    ('Agricultural Economics','0169-5150','en'),('Environmental and Resource Economics','0924-6460','en'),
    ('Economic Development and Cultural Change','0013-0079','en'),
    ('经济研究','0577-9154','zh'),('管理世界','1002-5502','zh'),('中国农村经济','1002-8870','zh'),
    ('中国工业经济','1006-480X','zh'),('经济学（季刊）','','zh'),('世界经济','1002-9621','zh'),
    ('中国人口·资源与环境','1002-2104','zh'),('农业经济问题','1000-6389','zh'),('中国农村观察','1006-4583','zh'),
    ('财经研究','1001-9952','zh'),
]

JOURNAL_ALIASES={
    '经济研究':'Economic Research Journal','管理世界':'Management World','中国农村经济':'Chinese Rural Economy',
    '中国工业经济':'China Industrial Economics','经济学（季刊）':'China Economic Quarterly',
    '世界经济':'The Journal of World Economy','中国人口·资源与环境':'China Population Resources and Environment',
    '农业经济问题':'Issues in Agricultural Economy','中国农村观察':'China Rural Survey',
    '财经研究':'Journal of Finance and Economics',
}

OFFICIAL_JOURNALS={
    '经济研究':'https://erj.ajcass.com/',
    '管理世界':'https://www.mwm.net.cn/',
    '中国农村经济':'https://zgncjj.ajcass.com/',
}

# Public issue/abstract pages only. No CNKI/Wanfang, PDF links or full-text pages.
SUFE_ISSUES=[f'https://qks.sufe.edu.cn/J/CJYJ/Article/{year}/{month:02d}/CN'
    for year in (2026,2025,2024,2023,2022) for month in (1,4,7,10)]
