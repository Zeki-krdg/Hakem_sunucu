import re

with open('templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Part 1: Replace HTML
html_pattern = re.compile(
    r'<div class="row g-2">.*?<div class="col-4"><span class="iha-label">ALPHA</span>.*?</div>\s*</div>',
    re.DOTALL
)
new_html = '<div class="row g-2" id="digerIhalarContainer" style="max-height: 400px; overflow-y: auto;">\n                            </div>'
content, num_subs = html_pattern.subn(new_html, content)
print(f"Replaced HTML: {num_subs}")

# Part 2: Replace JS
js_pattern = re.compile(
    r'// data\.takimlar nesnesinin.*?if \(data\.takimlar\?\.\["4"\]\)\s*document\.getElementById\(\'iha4Ekrani\'\)\.innerText =\s*JSON\.stringify\(data\.takimlar\["4"\], null, 2\);',
    re.DOTALL
)

new_js = '''// data.takimlar dinamik render
                    if (data.takimlar) {
                        const container = document.getElementById('digerIhalarContainer');
                        if (container) {
                            let html_content = "";
                            for (let t_no in data.takimlar) {
                                html_content += `
                                <div class="col-6 col-md-4 mb-2">
                                    <span class="iha-label">TAKIM ${t_no}</span>
                                    <pre class="code-box m-0" style="height:150px; font-size:0.6rem">${JSON.stringify(data.takimlar[t_no], null, 2)}</pre>
                                </div>`;
                            }
                            container.innerHTML = html_content;
                        }
                    }'''

content, num_subs = js_pattern.subn(new_js, content)
print(f"Replaced JS: {num_subs}")

with open('templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)
print("done")
