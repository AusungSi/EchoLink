package com.ruoyi.web.controller.connection;

import java.util.List;
import javax.servlet.http.HttpServletResponse;

import com.ruoyi.common.annotation.Anonymous;
import com.ruoyi.system.domain.dto.AnaAnnotationDto;
import com.ruoyi.system.domain.dto.AnaAnnotationParam;
import com.ruoyi.system.domain.dto.AnaParam;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.validation.annotation.Validated;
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
import com.ruoyi.system.domain.AnaAnnotation;
import com.ruoyi.system.service.IAnaAnnotationService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;


@RestController
@Api("标记管理")
@RequestMapping("/annotation/annotation")
public class AnaAnnotationController extends BaseController {
    @Autowired
    private IAnaAnnotationService anaAnnotationService;

    /**
     * 查询标记列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:annotation:list')")
    @GetMapping("/list")
    @ApiOperation("获取查询标注列表")
    public TableDataInfo list(AnaAnnotation anaAnnotation) {
        startPage();
        List<AnaAnnotation> list = anaAnnotationService.selectAnaAnnotationList(anaAnnotation);
        return getDataTable(list);
    }

    /**
     * 导出标记列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:annotation:export')")
    @Log(title = "标记", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaAnnotation anaAnnotation) {
        List<AnaAnnotation> list = anaAnnotationService.selectAnaAnnotationList(anaAnnotation);
        ExcelUtil<AnaAnnotation> util = new ExcelUtil<AnaAnnotation>(AnaAnnotation.class);
        util.exportExcel(response, list, "标记数据");
    }

    /**
     * 获取标记详细信息
     */
    @PreAuthorize("@ss.hasPermi('annotation:annotation:query')")
    @GetMapping(value = "/{id}")
    @ApiOperation("获取标记详细信息")
    public AjaxResult getInfo(@PathVariable("id") Long id) {
        return success(anaAnnotationService.selectAnaAnnotationById(id));
    }

    /**
     * 新增标记
     */
    @PreAuthorize("@ss.hasPermi('annotation:annotation:add')")
    @Log(title = "标记", businessType = BusinessType.INSERT)
    @PostMapping
    public AjaxResult add(@RequestBody AnaAnnotation anaAnnotation) {
        return toAjax(anaAnnotationService.insertAnaAnnotation(anaAnnotation));
    }

    /**
     * 修改标记
     */
    @PreAuthorize("@ss.hasPermi('annotation:annotation:edit')")
    @Log(title = "标记", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaAnnotation anaAnnotation) {
        return toAjax(anaAnnotationService.updateAnaAnnotation(anaAnnotation));
    }

//    /**
//     * 删除标记
//     */
//    @PreAuthorize("@ss.hasPermi('annotation:annotation:remove')")
//    @Log(title = "标记", businessType = BusinessType.DELETE)
//    @DeleteMapping("/{ids}")
//    public AjaxResult remove(@PathVariable Long[] ids) {
//        return toAjax(anaAnnotationService.deleteAnaAnnotationByIds(ids));
//    }

    @PreAuthorize("@ss.hasPermi('annotation:annotation:add')")
    @ApiOperation("保存多标记")
    @PostMapping("/save")
    public AjaxResult saveList(@RequestBody @Validated AnaParam param) {
        return anaAnnotationService.saveList(param);
    }
}
