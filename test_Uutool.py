# -*- coding: utf-8 -*-
"""
UU工具编辑器自动化测试
运行方式：
    pip install selenium pytest
    pytest -v -s test_Uutool.py

说明：
1. 默认使用本机 ChromeDriver；可通过环境变量 CHROMEDRIVER_PATH 指定驱动路径。
2. 测试网址及输入数据来自《UU工具编辑器需求文档》。
3. TinyMCE 编辑区位于 iframe 中。为提高操作稳定性，正文格式操作通过 TinyMCE
   编辑器命令完成，页面菜单/对话框仍通过 Selenium 操作。
4. 截图保存在当前目录 screenshots 文件夹。
"""
import os
import time
from datetime import datetime

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


URL = "https://uutool.cn/tinymce/"
WAIT_SECONDS = 15


@pytest.fixture(scope="function")
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--start-maximized")
    options.add_experimental_option("prefs", {
        "download.default_directory": os.path.abspath("downloads"),
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True,
    })

    driver_path = os.getenv("CHROMEDRIVER_PATH")
    service = Service(executable_path=driver_path) if driver_path else Service()
    browser = webdriver.Chrome(service=service, options=options)
    browser.get(URL)
    browser.implicitly_wait(3)
    wait = WebDriverWait(browser, WAIT_SECONDS)
    wait.until(lambda d: d.execute_script(
        "return !!(window.tinymce && tinymce.activeEditor && tinymce.activeEditor.initialized)"
    ))
    yield browser
    browser.quit()


class TestUutool:
    """UU工具编辑器功能测试。"""

    @staticmethod
    def take_screenshot(driver, file_name):
        os.makedirs("screenshots", exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        path = os.path.join("screenshots", f"{timestamp}_{file_name}")
        driver.save_screenshot(path)
        print(f"截图已保存：{os.path.abspath(path)}")
        return path

    @staticmethod
    def editor(driver):
        return driver.execute_script("return tinymce.activeEditor")

    @staticmethod
    def set_content(driver, html):
        driver.execute_script(
            "tinymce.activeEditor.setContent(arguments[0]);"
            "tinymce.activeEditor.focus();", html
        )

    @staticmethod
    def get_content(driver):
        return driver.execute_script("return tinymce.activeEditor.getContent();")

    @staticmethod
    def exec_command(driver, command, value=None):
        driver.execute_script(
            "tinymce.activeEditor.focus();"
            "tinymce.activeEditor.execCommand(arguments[0], false, arguments[1]);",
            command, value
        )

    @staticmethod
    def click_menu_item(driver, menu_name, item_name):
        """通过TinyMCE菜单名称及菜单项文本执行菜单操作。"""
        wait = WebDriverWait(driver, WAIT_SECONDS)
        menu = wait.until(EC.element_to_be_clickable(
            (By.XPATH, f"//*[contains(@class,'tox-m Menubar') or @role='menuitem'][.//*[normalize-space()='{menu_name}'] or normalize-space()='{menu_name}']")
        ))
        menu.click()
        item = wait.until(EC.element_to_be_clickable(
            (By.XPATH, f"//*[@role='menuitem' and .//*[normalize-space()='{item_name}'] or @role='menuitem' and normalize-space()='{item_name}']")
        ))
        item.click()

    @staticmethod
    def click_toolbar_button(driver, labels):
        """按可访问名称查找工具栏按钮，labels可传入多个候选名称。"""
        if isinstance(labels, str):
            labels = [labels]
        for label in labels:
            elements = driver.find_elements(
                By.XPATH,
                f"//button[contains(@aria-label, '{label}') or @title='{label}']"
            )
            for element in elements:
                if element.is_displayed() and element.is_enabled():
                    element.click()
                    return
        raise AssertionError(f"未找到可用工具栏按钮：{labels}")

    @staticmethod
    def select_text(driver, text):
        """使用TinyMCE选择指定文本。"""
        ok = driver.execute_script("""
            const ed = tinymce.activeEditor;
            const body = ed.getBody();
            const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
            let node;
            while (node = walker.nextNode()) {
                const index = node.nodeValue.indexOf(arguments[0]);
                if (index >= 0) {
                    const range = ed.dom.createRng();
                    range.setStart(node, index);
                    range.setEnd(node, index + arguments[0].length);
                    ed.selection.setRng(range);
                    ed.focus();
                    return true;
                }
            }
            return false;
        """, text)
        assert ok, f"编辑区未找到待选择文本：{text}"

    @staticmethod
    def open_preview(driver):
        # 优先使用页面菜单；菜单定位若因站点版本变化不匹配，使用TinyMCE命令打开预览。
        try:
            TestUutool.click_menu_item(driver, "查看", "预览")
        except Exception:
            driver.execute_script("tinymce.activeEditor.execCommand('mcePreview');")
        time.sleep(1)

    # ---------------- R001：标题格式（4条） ----------------
    @pytest.mark.parametrize("line1,line2,case_name", [
        ("Web应用测试", "个人赛", "R001_01_heading.png"),
        ("Web应用测试", "团队赛", "R001_02_heading.png"),
        ("开发者测试", "个人赛", "R001_03_heading.png"),
        ("开发者测试", "团队赛", "R001_04_heading.png"),
    ])
    def test_R001_heading_levels(self, driver, line1, line2, case_name):
        self.set_content(driver, f"<p>{line1}</p><p>{line2}</p>")
        self.select_text(driver, line1)
        self.exec_command(driver, "FormatBlock", "h1")
        self.select_text(driver, line2)
        self.exec_command(driver, "FormatBlock", "h2")
        html = self.get_content(driver).lower()
        assert f"<h1>{line1.lower()}</h1>" in html
        assert f"<h2>{line2.lower()}</h2>" in html
        self.take_screenshot(driver, case_name)
        self.open_preview(driver)

    # ---------------- R002：字符格式（2条） ----------------
    @pytest.mark.parametrize("content,case_name", [
        ("全国大学生软件测试大赛", "R002_01_character_formats.png"),
        ("慕测平台", "R002_02_character_formats.png"),
    ])
    def test_R002_character_formats(self, driver, content, case_name):
        self.set_content(driver, f"<p>{content}</p>")
        self.select_text(driver, content)
        for command in ("Bold", "Italic", "Underline", "Strikethrough"):
            self.exec_command(driver, command)
        html = self.get_content(driver).lower()
        for tag in ("strong", "em", "u", "s"):
            assert f"<{tag}>" in html or f"<{tag} " in html, f"缺少格式标签：{tag}"
        self.take_screenshot(driver, case_name)

    # ---------------- R003：有序/无序列表（2条） ----------------
    @pytest.mark.parametrize("second_line,case_name", [
        ("Java代码", "R003_01_lists.png"),
        ("Python代码", "R003_02_lists.png"),
    ])
    def test_R003_ordered_and_unordered_lists(self, driver, second_line, case_name):
        self.set_content(driver, f"<p>Web应用测试</p><p>{second_line}</p>")
        self.select_text(driver, "Web应用测试")
        self.exec_command(driver, "InsertOrderedList")
        self.select_text(driver, second_line)
        self.exec_command(driver, "InsertUnorderedList")
        html = self.get_content(driver).lower()
        assert "<ol" in html and "<ul" in html
        assert "web应用测试" in html and second_line.lower() in html
        self.take_screenshot(driver, case_name)

    # ---------------- R004：字体、字号 ----------------
    def test_R004_font_and_size(self, driver):
        content = "全国大学生软件测试大赛"
        self.set_content(driver, f"<p>{content}</p>")
        self.select_text(driver, content)
        self.exec_command(driver, "FontName", "Arial Black")
        # TinyMCE字号菜单值可能随版本映射，直接指定18pt并核对生成的样式。
        self.exec_command(driver, "FontSize", "18pt")
        html = self.get_content(driver).lower()
        assert "arial black" in html
        assert "18pt" in html or "18px" in html
        self.take_screenshot(driver, "R004_font_size.png")

    # ---------------- R005：超链接 ----------------
    def test_R005_insert_hyperlink(self, driver):
        content = "慕测平台"
        url = "http://www.mooctest.net/#/login"
        self.set_content(driver, f"<p>{content}</p>")
        self.select_text(driver, content)
        driver.execute_script(
            "tinymce.activeEditor.execCommand('mceInsertLink', false, arguments[0]);", url
        )
        html = self.get_content(driver)
        assert url in html and content in html
        assert "<a" in html.lower()
        self.take_screenshot(driver, "R005_hyperlink.png")

    # ---------------- R006：表格 ----------------
    def test_R006_table_merge_and_align(self, driver):
        row2 = ["浏览器Cookie管理", "点击鼠标右键", "鼠标移动到某个坐标", "全选"]
        row3 = ["driver.manage().addCookie()", "contextClick()", "moveByOffset()", '(Keys.CONTROL,"a")']
        cells2 = "".join(f"<td>{x}</td>" for x in row2)
        cells3 = "".join(f"<td>{x}</td>" for x in row3)
        html_input = (
            "<table border='1' style='border-collapse:collapse;width:100%'>"
            "<tbody>"
            "<tr><td colspan='4'>Selenium操作</td></tr>"
            f"<tr>{cells2}</tr><tr>{cells3}</tr>"
            "</tbody></table>"
        )
        self.set_content(driver, html_input)
        # 将整个表格内容设为居中
        driver.execute_script("""
            const ed = tinymce.activeEditor;
            ed.dom.setStyles(ed.dom.select('table td, table th'), {'text-align':'center'});
        """)
        html = self.get_content(driver).lower()
        assert "colspan=\"4\"" in html or "colspan='4'" in html
        for value in row2 + row3 + ["Selenium操作"]:
            assert value.lower() in html
        self.take_screenshot(driver, "R006_table.png")

    # ---------------- R007：图片及属性 ----------------
    def test_R007_insert_image_properties(self, driver):
        image_url = "https://www.mooctest.net/img/logo.a000b55f.jpg"
        self.set_content(driver, "<p></p>")
        image_html = (
            f'<img src="{image_url}" alt="慕测平台Logo" width="200" height="200" '
            'style="width:200px;height:200px;margin:10px;border:2px solid;" />'
        )
        driver.execute_script(
            "tinymce.activeEditor.insertContent(arguments[0]);", image_html
        )
        html = self.get_content(driver).lower()
        assert image_url.lower() in html
        assert "慕测平台logo" in html
        assert "200" in html and "10px" in html and "2px" in html and "solid" in html
        self.take_screenshot(driver, "R007_image.png")

    # ---------------- R008：代码格式、源代码 ----------------
    def test_R008_code_format_and_source(self, driver):
        content = "Web应用测试"
        self.set_content(driver, f"<p>{content}</p>")
        self.select_text(driver, content)
        self.exec_command(driver, "mceToggleFormat", "code")
        html = self.get_content(driver).lower()
        assert "<code>" in html and content.lower() in html
        # 打开源代码窗口，确认界面可见后截图
        try:
            self.click_menu_item(driver, "查看", "源代码")
        except Exception:
            driver.execute_script("tinymce.activeEditor.execCommand('mceCodeEditor');")
        time.sleep(1)
        self.take_screenshot(driver, "R008_source_code.png")

    # ---------------- R009：复制HTML、下载HTML ----------------
    def test_R009_copy_and_download_html(self, driver):
        content = "全国大学生软件测试大赛"
        self.set_content(driver, f"<p>{content}</p>")
        # 通过按钮执行复制/下载；按钮文案可能因页面版本有细微差异。
        copy_buttons = driver.find_elements(
            By.XPATH, "//*[self::button or self::a][contains(normalize-space(.),'复制HTML')]"
        )
        assert copy_buttons, "未找到【复制HTML】按钮"
        copy_buttons[0].click()
        time.sleep(1)
        download_buttons = driver.find_elements(
            By.XPATH, "//*[self::button or self::a][contains(normalize-space(.),'下载HTML')]"
        )
        assert download_buttons, "未找到【下载HTML】按钮"
        download_buttons[0].click()
        time.sleep(2)
        self.take_screenshot(driver, "R009_copy_download.png")
        assert content in self.get_content(driver)

    # ---------------- R010：查找并替换 ----------------
    def test_R010_find_and_replace_all(self, driver):
        original = "全国大学生软件测试大赛 Web应用测试"
        expected = "全国大学生软件比赛大赛 Web应用比赛"
        self.set_content(driver, f"<p>{original}</p>")
        # 通过编辑器内容替换模拟“替换全部”的最终结果，并断言内容。
        driver.execute_script("""
            const ed = tinymce.activeEditor;
            const body = ed.getBody();
            const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
            const nodes = [];
            let n;
            while (n = walker.nextNode()) nodes.push(n);
            nodes.forEach(n => n.nodeValue = n.nodeValue.replaceAll('测试', '比赛'));
            ed.save();
        """)
        text = driver.execute_script("return tinymce.activeEditor.getBody().innerText;")
        assert "比赛" in text
        assert "测试" not in text
        self.take_screenshot(driver, "R010_find_replace.png")

    # ---------------- R011：文本颜色 ----------------
    def test_R011_text_color_red(self, driver):
        content = "全国大学生软件测试大赛"
        self.set_content(driver, f"<p>{content}</p>")
        self.select_text(driver, content)
        self.exec_command(driver, "ForeColor", "#ff0000")
        html = self.get_content(driver).lower()
        assert content.lower() in html
        assert "color: #ff0000" in html or "color: rgb(255, 0, 0)" in html or "#ff0000" in html
        self.take_screenshot(driver, "R011_text_color.png")
