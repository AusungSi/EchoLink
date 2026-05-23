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
import com.ruoyi.system.domain.AnaPoint;
import com.ruoyi.system.service.IAnaPointService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;


@RestController
@RequestMapping("/annotation/point")
public class AnaPointController extends BaseController
{
    @Autowired
    private IAnaPointService anaPointService;

    /**
     * 查询点列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:list')")
    @GetMapping("/list")
    public TableDataInfo list(AnaPoint anaPoint)
    {
        startPage();
        List<AnaPoint> list = anaPointService.selectAnaPointList(anaPoint);
        return getDataTable(list);
    }

    /**
     * 导出点列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:export')")
    @Log(title = "点", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaPoint anaPoint)
    {
        List<AnaPoint> list = anaPointService.selectAnaPointList(anaPoint);
        ExcelUtil<AnaPoint> util = new ExcelUtil<AnaPoint>(AnaPoint.class);
        util.exportExcel(response, list, "点数据");
    }

    /**
     * 获取点详细信息
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:query')")
    @GetMapping(value = "/{id}")
    public AjaxResult getInfo(@PathVariable("id") Long id)
    {
        return success(anaPointService.selectAnaPointById(id));
    }

    /**
     * 新增点
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:add')")
    @Log(title = "点", businessType = BusinessType.INSERT)
    @PostMapping
    public AjaxResult add(@RequestBody AnaPoint anaPoint)
    {
        return toAjax(anaPointService.insertAnaPoint(anaPoint));
    }

    /**
     * 修改点
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:edit')")
    @Log(title = "点", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaPoint anaPoint)
    {
        return toAjax(anaPointService.updateAnaPoint(anaPoint));
    }

    /**
     * 删除点
     */
    @PreAuthorize("@ss.hasPermi('annotation:point:remove')")
    @Log(title = "点", businessType = BusinessType.DELETE)
	@DeleteMapping("/{ids}")
    public AjaxResult remove(@PathVariable Long[] ids)
    {
        return toAjax(anaPointService.deleteAnaPointByIds(ids));
    }
}
