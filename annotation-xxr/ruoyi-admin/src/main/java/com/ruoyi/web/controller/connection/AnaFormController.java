package com.ruoyi.web.controller.connection;

import java.util.List;
import javax.servlet.http.HttpServletResponse;

import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import com.ruoyi.common.annotation.Log;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.enums.BusinessType;
import com.ruoyi.system.domain.AnaForm;
import com.ruoyi.system.service.IAnaFormService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;

@RestController
@Api("诊断单管理")
@RequestMapping("/annotation/form")
public class AnaFormController extends BaseController
{
    @Autowired
    private IAnaFormService anaFormService;

    /**
     * 查询诊断单，字段待定列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:list')")
    @GetMapping("/list")
    @ApiOperation("获取诊断单列表")
    public TableDataInfo list(AnaForm anaForm)
    {
        startPage();
        List<AnaForm> list = anaFormService.selectAnaFormList(anaForm);
        return getDataTable(list);
    }

    /**
     * 导出诊断单，字段待定列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:export')")
    @Log(title = "诊断单，字段待定", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaForm anaForm)
    {
        List<AnaForm> list = anaFormService.selectAnaFormList(anaForm);
        ExcelUtil<AnaForm> util = new ExcelUtil<AnaForm>(AnaForm.class);
        util.exportExcel(response, list, "诊断单，字段待定数据");
    }

    /**
     * 获取诊断单，字段待定详细信息
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:query')")
    @GetMapping(value = "/{id}")
    public AjaxResult getInfo(@PathVariable("id") Long id)
    {
        return success(anaFormService.selectAnaFormById(id));
    }

    /**
     * 新增诊断单，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:add')")
    @Log(title = "诊断单，字段待定", businessType = BusinessType.INSERT)
    @PostMapping
    public AjaxResult add(@RequestBody AnaForm anaForm)
    {
        return toAjax(anaFormService.insertAnaForm(anaForm));
    }

    /**
     * 修改诊断单，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:edit')")
    @Log(title = "诊断单，字段待定", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaForm anaForm)
    {
        return toAjax(anaFormService.updateAnaForm(anaForm));
    }

    /**
     * 删除诊断单，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:form:remove')")
    @Log(title = "诊断单，字段待定", businessType = BusinessType.DELETE)
	@DeleteMapping("/{ids}")
    public AjaxResult remove(@PathVariable Long[] ids)
    {
        return toAjax(anaFormService.deleteAnaFormByIds(ids));
    }
}
