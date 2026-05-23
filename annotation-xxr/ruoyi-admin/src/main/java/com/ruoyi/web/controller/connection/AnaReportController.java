package com.ruoyi.web.controller.connection;

import java.util.List;
import javax.servlet.http.HttpServletResponse;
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
import com.ruoyi.system.domain.AnaReport;
import com.ruoyi.system.service.IAnaReportService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;


@RestController
@RequestMapping("/annotation/report")
public class AnaReportController extends BaseController
{
    @Autowired
    private IAnaReportService anaReportService;

    /**
     * 查询诊断报告，字段待定列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:list')")
    @GetMapping("/list")
    public TableDataInfo list(AnaReport anaReport)
    {
        startPage();
        List<AnaReport> list = anaReportService.selectAnaReportList(anaReport);
        return getDataTable(list);
    }

    /**
     * 导出诊断报告，字段待定列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:export')")
    @Log(title = "诊断报告，字段待定", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaReport anaReport)
    {
        List<AnaReport> list = anaReportService.selectAnaReportList(anaReport);
        ExcelUtil<AnaReport> util = new ExcelUtil<AnaReport>(AnaReport.class);
        util.exportExcel(response, list, "诊断报告，字段待定数据");
    }

    /**
     * 获取诊断报告，字段待定详细信息
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:query')")
    @GetMapping(value = "/{id}")
    public AjaxResult getInfo(@PathVariable("id") Long id)
    {
        return success(anaReportService.selectAnaReportById(id));
    }

    /**
     * 新增诊断报告，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:add')")
    @Log(title = "诊断报告，字段待定", businessType = BusinessType.INSERT)
    @PostMapping
    public AjaxResult add(@RequestBody AnaReport anaReport)
    {
        return toAjax(anaReportService.insertAnaReport(anaReport));
    }

    /**
     * 修改诊断报告，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:edit')")
    @Log(title = "诊断报告，字段待定", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaReport anaReport)
    {
        return toAjax(anaReportService.updateAnaReport(anaReport));
    }

    /**
     * 删除诊断报告，字段待定
     */
    @PreAuthorize("@ss.hasPermi('annotation:report:remove')")
    @Log(title = "诊断报告，字段待定", businessType = BusinessType.DELETE)
	@DeleteMapping("/{ids}")
    public AjaxResult remove(@PathVariable Long[] ids)
    {
        return toAjax(anaReportService.deleteAnaReportByIds(ids));
    }
}
