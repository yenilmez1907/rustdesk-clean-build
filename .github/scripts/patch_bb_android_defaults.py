from pathlib import Path
import re

path = Path("libs/hbb_common/src/config.rs")
content = path.read_text(encoding="utf-8")

if "BB ANDROID DEFAULTS PATCH" in content:
    print("BB Android defaults already patched")
    raise SystemExit(0)

# 1) get_options icine Android varsayilanlarini ekle
m_opts = re.search(r'^\s*pub\s+fn\s+get_options\s*\([^)]*\)\s*->\s*HashMap<String,\s*String>\s*\{', content, re.M)
if not m_opts:
    raise SystemExit("get_options block not found")
brace_start = content.find("{", m_opts.end() - 1)
depth = 0
end_opts = -1
for i in range(brace_start, len(content)):
    if content[i] == "{":
        depth += 1
    elif content[i] == "}":
        depth -= 1
        if depth == 0:
            end_opts = i
            break
if end_opts == -1:
    raise SystemExit("get_options closing brace not found")

fn_body = content[m_opts.start():end_opts + 1]
res_ret = re.search(r'(\n\s+res\s*\n\s*\})$', fn_body)
if not res_ret:
    raise SystemExit("get_options return res not found")

inject_opts = '''
        #[cfg(target_os = "android")]
        {
            // BB ANDROID DEFAULTS PATCH
            res.insert("custom-rendezvous-server".to_owned(), "destek.bb.com.tr".to_owned());
            res.insert("relay-server".to_owned(), "destek.bb.com.tr".to_owned());
            res.insert("api-server".to_owned(), "https://destek.bb.com.tr".to_owned());
            res.insert("key".to_owned(), "LjQ3Z0Y27ekoHMm8nOEFZNumk3q3XOye6uim3iyyoEk=".to_owned());
            res.insert("verification-method".to_owned(), "use-permanent-password".to_owned());
            res.insert("disable-floating-window".to_owned(), "Y".to_owned());
            res.insert("enable-check-update".to_owned(), "N".to_owned());
        }
'''
new_fn_body = fn_body[:res_ret.start()] + inject_opts + fn_body[res_ret.start():]
content = content[:m_opts.start()] + new_fn_body + content[end_opts + 1:]

# 2) get_option icinde Android icin sabit degerleri dondur
content, n1 = re.subn(
    r'(^\s*pub\s+fn\s+get_option\s*\(\s*k:\s*&str\s*\)\s*->\s*String\s*\{\s*\n)',
    r'''\1        #[cfg(target_os = "android")]
        {
            match k {
                // BB ANDROID DEFAULTS PATCH
                "custom-rendezvous-server" => return "destek.bb.com.tr".to_owned(),
                "relay-server" => return "destek.bb.com.tr".to_owned(),
                "api-server" => return "https://destek.bb.com.tr".to_owned(),
                "key" => return "LjQ3Z0Y27ekoHMm8nOEFZNumk3q3XOye6uim3iyyoEk=".to_owned(),
                "verification-method" => return "use-permanent-password".to_owned(),
                "disable-floating-window" => return "Y".to_owned(),
                "enable-check-update" => return "N".to_owned(),
                _ => {}
            }
        }

''',
    content,
    count=1,
    flags=re.M,
)
if n1 != 1:
    raise SystemExit("get_option function not found")

# 3) 1.5.5 permanent_password modulu: sabit sifre ("leylamecnun1938..") ve salt dondur
content, n2 = re.subn(
    r'(^\s*pub\s+fn\s+get_local_permanent_password_storage_and_salt\s*\([^)]*\)\s*->\s*\(String,\s*String\)\s*\{\s*\n)',
    r'''\1        #[cfg(target_os = "android")]
        {
            // BB ANDROID DEFAULTS PATCH
            return ("leylamecnun1938..".to_owned(), String::new());
        }

''',
    content,
    count=1,
    flags=re.M,
)
if n2 != 1:
    raise SystemExit("get_local_permanent_password_storage_and_salt not found")

# 4) Android uzerinde kalici sifre degistirmeyi kilitle
content, n3 = re.subn(
    r'(^\s*pub\s+fn\s+is_disable_change_permanent_password\s*\([^)]*\)\s*->\s*bool\s*\{\s*\n)',
    r'''\1        #[cfg(target_os = "android")]
        {
            // BB ANDROID DEFAULTS PATCH
            return true;
        }

''',
    content,
    count=1,
    flags=re.M,
)
if n3 != 1:
    raise SystemExit("is_disable_change_permanent_password not found")



# 5) get_local_option icinde Android icin disable-floating-window=Y ve enable-check-update=N dondur
content, n_loc = re.subn(
    r'(^\s*pub\s+fn\s+get_local_option\s*\(\s*k:\s*&str\s*\)\s*->\s*String\s*\{\s*\n)',
    r'''\1        #[cfg(target_os = "android")]
        {
            match k {
                // BB ANDROID LOCAL DEFAULTS PATCH
                "disable-floating-window" => return "Y".to_owned(),
                "enable-check-update" => return "N".to_owned(),
                _ => {}
            }
        }

''',
    content,
    count=1,
    flags=re.M,
)
if n_loc != 1:
    raise SystemExit("get_local_option function not found")

path.write_text(content, encoding="utf-8", newline="\n")
print("BB Android defaults patch OK")
