"""小程序端首页目录接口用例（无需 token，只读）。

种子分类：1005000「居家」是一级分类，其下二级分类包括 1005002 等。
"""

CAT_L1 = 1005000
CAT_L2 = 1005002


class TestWxCatalog:
    def test_index(self, wx_catalog_api):
        """首页目录：返回当前分类、分类列表、当前子分类"""
        body = wx_catalog_api.index().json()
        assert body["errno"] == 0
        data = body["data"]
        for key in ("currentCategory", "categoryList", "currentSubCategory"):
            assert key in data
        assert isinstance(data["categoryList"], list) and len(data["categoryList"]) > 0

    def test_index_with_id(self, wx_catalog_api):
        """指定一级分类 id 查首页目录"""
        body = wx_catalog_api.index(CAT_L1).json()
        assert body["errno"] == 0
        assert body["data"]["currentCategory"]["id"] == CAT_L1

    def test_current_l1(self, wx_catalog_api):
        """current 查一级分类：返回分类本身和子分类列表"""
        body = wx_catalog_api.current(CAT_L1).json()
        assert body["errno"] == 0
        assert body["data"]["currentCategory"]["id"] == CAT_L1
        assert len(body["data"]["currentSubCategory"]) > 0

    def test_current_l2(self, wx_catalog_api):
        """current 查二级分类：返回分类本身"""
        body = wx_catalog_api.current(CAT_L2).json()
        assert body["errno"] == 0
        assert body["data"]["currentCategory"]["id"] == CAT_L2

    def test_current_not_exist(self, wx_catalog_api):
        """不存在的分类 id：errno=402 参数值不对"""
        body = wx_catalog_api.current(123).json()
        assert body["errno"] == 402
        assert body["errmsg"] == "参数值不对"

    def test_current_missing_id(self, wx_catalog_api):
        """不传 id：errno=402，提示参数不能为 null"""
        body = wx_catalog_api.request("GET", "/wx/catalog/current").json()
        assert body["errno"] == 402
        assert "null" in body["errmsg"].lower()  # 文案随 JVM 语言变化，只断言关键词

    def test_all_catalog(self, wx_catalog_api):
        """all：返回所有分类，包含 allList 映射"""
        body = wx_catalog_api.all_catalog().json()
        assert body["errno"] == 0
        assert isinstance(body["data"]["allList"], dict)
        assert len(body["data"]["allList"]) > 0

    def test_first_category(self, wx_catalog_api):
        """getfirstcategory：返回一级分类列表"""
        body = wx_catalog_api.first_category().json()
        assert body["errno"] == 0
        assert isinstance(body["data"], list) and len(body["data"]) > 0
        assert body["data"][0]["pid"] == 0

    def test_second_category(self, wx_catalog_api):
        """getsecondcategory：按父分类返回二级分类列表"""
        body = wx_catalog_api.second_category(CAT_L1).json()
        assert body["errno"] == 0
        assert isinstance(body["data"], list) and len(body["data"]) > 0
        assert all(c["pid"] == CAT_L1 for c in body["data"])

    def test_second_category_not_exist(self, wx_catalog_api):
        """不存在的父分类：返回空列表，不报错"""
        body = wx_catalog_api.second_category(999999).json()
        assert body["errno"] == 0
        assert body["data"] == []
