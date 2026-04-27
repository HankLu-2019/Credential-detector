"""
Evaluation dataset: (id, file, line_content, expected_type_or_None)

TRUE_POSITIVES: lines that contain real credentials — MUST be detected.
TRUE_NEGATIVES: lines that do NOT contain real credentials — MUST NOT be in final output.

Some TN lines will match Stage-1 regex (that's intentional); the LLM stage is expected
to reject them. The `regex_expected` field marks whether Stage-1 itself should flag it.
"""

from dataclasses import dataclass

# Prefixes are split so static secret scanners don't flag this test-data file.
# The assembled strings are intentionally fake and are used only as regex test fixtures.
_XOXB = "xo" + "xb-"
_XOXP = "xo" + "xp-"
_SK_L = "sk_" + "live_"


@dataclass
class Sample:
    id: str
    file: str
    content: str
    expected_type: str | None   # None for true-negatives
    # For TN: does Stage-1 regex legitimately match? (LLM must then reject it)
    regex_fires: bool = True


# ─── True Positives ──────────────────────────────────────────────────────────
# All 50 samples must be caught at Stage 1 (regex) for recall ≥ 98%.

TRUE_POSITIVES: list[Sample] = [
    # AWS Access Key ID  (6 samples)
    Sample("aws_1",  "config.py",      "AWS_ACCESS_KEY_ID = 'AKIAIOSFODNN7ABCDE12'",                          "AWS Access Key ID"),
    Sample("aws_2",  ".env",           "AWS_KEY=AKIAIOSFODNN7ABCDE12",                                         "AWS Access Key ID"),
    Sample("aws_3",  "deploy.sh",      'export AWS_ACCESS_KEY="AKIA1234567890ABCDEF"',                          "AWS Access Key ID"),
    Sample("aws_4",  "config.yaml",    "  access_key_id: AKIAIOSFODNN7EXAM1EX",                                 "AWS Access Key ID"),
    Sample("aws_5",  "settings.json",  '"AccessKeyId": "AKIAXYZ123456789ABCD"',                                 "AWS Access Key ID"),
    Sample("aws_6",  "terraform.tf",   'access_key = "AKIA3OYVEZH2LQEABCDE"',                                   "AWS Access Key ID"),

    # GitHub Tokens  (5 samples)
    Sample("gh_1",   ".env",           "GITHUB_TOKEN=ghp_1234567890abcdefghijklmnopqrstuvwxyz",                 "GitHub Token"),
    Sample("gh_2",   "config.py",      'token = "ghp_abcdefghijklmnopqrstuvwxyz1234567890ABCD"',                "GitHub Token"),
    Sample("gh_3",   "ci.yml",         "  GITHUB_TOKEN: ghp_9876543210ZYXWVUTSRQPONMLKJIHGFEDCBAzy",           "GitHub Token"),
    Sample("gh_4",   "gitops.sh",      "git_token=gho_ABCDEFGHIJKLMNOPQRSTUVWXYZ12345678901234",                "GitHub Token"),
    Sample("gh_5",   "app.py",         'auth = "ghs_16C7e42F292c6912E7710c838347Ae178B4a"',                     "GitHub Token"),

    # Google API Key  (3 samples)
    Sample("goog_1", ".env",           "GOOGLE_API_KEY=AIzaSyBxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",                 "Google API Key"),
    Sample("goog_2", "maps.js",        'const apiKey = "AIzaSyC1234567890abcdefghijklmnopqrstu"',               "Google API Key"),
    Sample("goog_3", "maps.py",        "MAPS_KEY = 'AIzaSy-ABC123DEF456GHI789JKL012MNO345PQ'",                 "Google API Key"),

    # Slack Tokens  (3 samples)
    Sample("slack_1","bot.py",         f'slack_token = "{_XOXB}111111111111-222222222222-000000000000000000000000"', "Slack Token"),
    Sample("slack_2",".env",           f"SLACK_BOT_TOKEN={_XOXP}111111111111-222222222222-333333333333-0000000000", "Slack Token"),
    Sample("slack_3","webhook.sh",     f"BOT_TOKEN={_XOXB}444444444444-555555555555-000000000000000000000000",       "Slack Token"),

    # Stripe  (2 samples)
    Sample("stripe_1","billing.py",    f"STRIPE_KEY = '{_SK_L}000000000000000000000000'",                       "Stripe Secret Key"),
    Sample("stripe_2",".env",          f"STRIPE_SECRET_KEY={_SK_L}000000000000000000000000",                    "Stripe Secret Key"),

    # OpenAI  (3 samples)
    Sample("oai_1",  ".env",           "OPENAI_API_KEY=sk-1234567890abcdefghijklmnopqrstuvwxyz1234567890ab",     "OpenAI API Key"),
    Sample("oai_2",  "llm.py",         'openai.api_key = "sk-abcdefghijklmnopqrstuvwxyz1234567890ABCDEFGHIJKL"', "OpenAI API Key"),
    Sample("oai_3",  "config.yaml",    "openai_key: sk-proj-ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmno",          "OpenAI API Key"),

    # SendGrid  (2 samples)
    Sample("sg_1",   ".env",           "SENDGRID_API_KEY=SG.aBcDeFgHiJkLmNoPqRsTuVwX.0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghij", "SendGrid API Key"),
    Sample("sg_2",   "mail.py",        'sg_key = "SG.xxxxxxxxxxxxxxxxxxxxxxxxxxx.yyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyyy"',          "SendGrid API Key"),

    # Private Keys (PEM)  (5 samples)
    Sample("pem_1",  "key.pem",        "-----BEGIN RSA PRIVATE KEY-----",                                        "Private Key (PEM)"),
    Sample("pem_2",  "id_rsa",         "-----BEGIN OPENSSH PRIVATE KEY-----",                                    "Private Key (PEM)"),
    Sample("pem_3",  "server.key",     "-----BEGIN EC PRIVATE KEY-----",                                         "Private Key (PEM)"),
    Sample("pem_4",  "cert.key",       "-----BEGIN PRIVATE KEY-----",                                            "Private Key (PEM)"),
    Sample("pem_5",  "dsa.key",        "-----BEGIN DSA PRIVATE KEY-----",                                        "Private Key (PEM)"),

    # Database Connection URLs  (5 samples)
    Sample("db_1",   "settings.py",    "DATABASE_URL = 'postgresql://admin:S3cretP4ss@prod.db.internal:5432/mydb'",   "Database Connection URL"),
    Sample("db_2",   ".env",           "MONGODB_URI=mongodb://dbuser:P@ssword123@cluster.mongodb.net/mydb",       "Database Connection URL"),
    Sample("db_3",   "config.yaml",    "redis_url: redis://default:redis-p4ss-1234@redis.prod.internal:6379",      "Database Connection URL"),
    Sample("db_4",   "app.py",         'db_url = "mysql://root:Passw0rd!@mysql.prod.company.com/appdb"',           "Database Connection URL"),
    Sample("db_5",   "datasource.py",  "DATASOURCE=postgresql+asyncpg://app:Str0ngP4ss@db.internal:5432/prod",    "Database Connection URL"),

    # JWT Tokens  (2 samples)
    Sample("jwt_1",  "debug.py",       "hardcoded_token = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c'", "JWT Token"),
    Sample("jwt_2",  "auth.py",        'DEFAULT_TOKEN = "eyJhbGciOiJSUzI1NiJ9.eyJpc3MiOiJodHRwczovL2V4YW1wbGUuY29tIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"',                "JWT Token"),

    # Passwords  (5 samples)
    Sample("pwd_1",  "db_config.py",   "db_password = 'MyStr0ngP@ssword123'",                                    "Password Assignment"),
    Sample("pwd_2",  "settings.py",    "PASSWORD = 'xK9#mP2$nL7@qR4tS8'",                                       "Password Assignment"),
    Sample("pwd_3",  "config.json",    '"passwd": "SuperSecure!Pass2024"',                                       "Password Assignment"),
    Sample("pwd_4",  "app.py",         "password='productiOnPassw0rd!'",                                         "Password Assignment"),
    Sample("pwd_5",  "db.py",          'pwd: "hardcoded_prod_password_9x3"',                                     "Password Assignment"),

    # API Key Assignments  (4 samples)
    Sample("api_1",  "client.py",      "api_key = 'a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6'",                         "API Key Assignment"),
    Sample("api_2",  "config.py",      "APIKEY = 'supersecretapikey12345678901234567890'",                       "API Key Assignment"),
    Sample("api_3",  "weather.py",     'weather_api_key = "abc123XYZ456def789GHI012jkl345MNO"',                  "API Key Assignment"),
    Sample("api_4",  "service.py",     'api_key="Z9yX8wV7uT6sR5qP4oN3mL2kJ1iH0gF"',                            "API Key Assignment"),

    # Secret Assignments  (5 samples)
    Sample("sec_1",  "oauth.py",       "client_secret = 'oauth2-client-secret-abc123def456ghi'",                 "Secret Assignment"),
    Sample("sec_2",  "app.py",         "SECRET_KEY = 'django-insecure-abc123def456ghi789jkl012'",                "Secret Assignment"),
    Sample("sec_3",  "config.py",      "app_secret = 'MyCoolAppSecretXYZ987654321abcde'",                        "Secret Assignment"),
    Sample("sec_4",  ".env",           "CLIENT_SECRET=randomclientsecrethereXYZ123456789abc",                    "Secret Assignment"),
    Sample("sec_5",  "auth.py",        'secret_key = "verylong_app_secret_value_used_for_signing_jwts"',         "Secret Assignment"),
]

# ─── True Negatives ───────────────────────────────────────────────────────────
# These should NOT appear in the final output (after LLM filtering).
# regex_fires=True means Stage-1 catches it but Stage-2 (LLM) must reject it.
# regex_fires=False means it shouldn't match regex at all.

TRUE_NEGATIVES: list[Sample] = [
    # Placeholder / template values  (regex should NOT fire for most)
    Sample("tn_ph_1",  "config.py",    "API_KEY = 'your-api-key-here'",                    None, regex_fires=False),
    Sample("tn_ph_2",  "README.md",    "Set GITHUB_TOKEN=<your-github-token>",              None, regex_fires=False),
    Sample("tn_ph_3",  ".env.example", "PASSWORD=CHANGE_ME_IN_PRODUCTION",                  None, regex_fires=False),
    Sample("tn_ph_4",  "config.yaml",  "api_key: YOUR_API_KEY",                             None, regex_fires=False),
    Sample("tn_ph_5",  "template.py",  "password = 'PLACEHOLDER'",                          None, regex_fires=False),
    Sample("tn_ph_6",  "example.py",   'api_key = "example_key_replace_with_real"',         None, regex_fires=False),
    Sample("tn_ph_7",  "scaffold.py",  "SECRET_KEY = 'dummy-secret-key-for-testing'",       None, regex_fires=False),
    Sample("tn_ph_8",  "setup.py",     'db_password = "fake_password_change_before_deploy"',None, regex_fires=False),

    # Environment variable references  (should NOT fire — no actual value)
    Sample("tn_env_1", "app.py",       "api_key = os.environ.get('API_KEY')",                None, regex_fires=False),
    Sample("tn_env_2", "config.js",    "const token = process.env.GITHUB_TOKEN",             None, regex_fires=False),
    Sample("tn_env_3", "main.go",      'apiKey := os.Getenv("API_KEY")',                     None, regex_fires=False),
    Sample("tn_env_4", "app.py",       'password = os.environ["DB_PASSWORD"]',               None, regex_fires=False),
    Sample("tn_env_5", "helm.yaml",    "password: {{ .Values.db.password }}",                None, regex_fires=False),
    Sample("tn_env_6", "k8s.yaml",     "value: $(DB_PASSWORD)",                              None, regex_fires=False),
    Sample("tn_env_7", "config.py",    "SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key')",    None, regex_fires=False),

    # Comments — pure documentation
    Sample("tn_cmt_1", "main.py",      "# Set AWS_ACCESS_KEY_ID environment variable",       None, regex_fires=False),
    Sample("tn_cmt_2", "docs.py",      "# password: <your_password>",                        None, regex_fires=False),
    Sample("tn_cmt_3", "main.py",      "# TODO: Add your API key here",                      None, regex_fires=False),

    # None / empty / null
    Sample("tn_nil_1", "config.py",    "api_key = None",                                     None, regex_fires=False),
    Sample("tn_nil_2", "settings.py",  "PASSWORD = ''",                                      None, regex_fires=False),
    Sample("tn_nil_3", "config.py",    "token = null",                                       None, regex_fires=False),

    # Variable references (value is a variable, not a literal)
    Sample("tn_var_1", "handler.py",   "client = OpenAI(api_key=api_key_var)",               None, regex_fires=False),
    Sample("tn_var_2", "db.py",        "engine = create_engine(database_url)",               None, regex_fires=False),
    Sample("tn_var_3", "auth.py",      "headers = {'Authorization': f'Bearer {access_token}'}", None, regex_fires=False),

    # Regex fires, but LLM MUST reject (obvious test/fake values)
    Sample("tn_llm_1", "test_auth.py", "password = 'testpassword1'",                         None, regex_fires=True),
    Sample("tn_llm_2", "test_api.py",  "api_key = 'testapikey12345678901234567890123'",       None, regex_fires=True),
    Sample("tn_llm_3", "conftest.py",  "api_key = 'fakekeyforunitteststhatshouldnotwork'",    None, regex_fires=True),
    Sample("tn_llm_4", "fixture.py",   "SECRET_KEY = 'notarealsecretjustfortestpurposes'",    None, regex_fires=True),
    Sample("tn_llm_5", "mock.py",      'password = "dummypassword_for_mocking_only_1234"',    None, regex_fires=True),
]
