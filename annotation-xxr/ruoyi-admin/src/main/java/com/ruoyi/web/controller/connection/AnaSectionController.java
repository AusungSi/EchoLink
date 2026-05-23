package com.ruoyi.web.controller.connection;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.ruoyi.common.annotation.Anonymous;
import com.ruoyi.system.domain.AnaAnnotation;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.dto.AnaSectionSqlCon;
import com.ruoyi.system.mapper.AnaAnnotationMapper;
import com.ruoyi.system.mapper.AnaSectionMapper;
import com.ruoyi.web.controller.tool.PermissionCheck;
import io.swagger.annotations.Api;
import io.swagger.annotations.ApiOperation;
import org.apache.ibatis.session.ExecutorType;
import org.apache.ibatis.session.SqlSession;
import org.apache.ibatis.session.SqlSessionFactory;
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
import com.ruoyi.system.domain.AnaSection;
import com.ruoyi.system.service.IAnaSectionService;
import com.ruoyi.common.utils.poi.ExcelUtil;
import com.ruoyi.common.core.page.TableDataInfo;


@Api
@RestController
@RequestMapping("/annotation/section")
public class AnaSectionController extends BaseController {
    @Autowired
    private IAnaSectionService anaSectionService;
    @Resource
    private SqlSessionFactory sqlSessionFactory;

    /**
     * 查询切片列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:list')")
    @GetMapping("/list")
    public TableDataInfo list(AnaSection anaSection) {
        startPage();
        List<AnaSection> list = anaSectionService.selectAnaSectionList(anaSection);
        return getDataTable(list);
    }

    @PreAuthorize("@ss.hasPermi('annotation:section:list')")
    @GetMapping("/get/list")
    @ApiOperation("查询切片列表")
    public AjaxResult getList(Long patientId) {
        return AjaxResult.success(anaSectionService.getList(patientId));
    }

    /**
     * 导出切片列表
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:export')")
    @Log(title = "切片", businessType = BusinessType.EXPORT)
    @PostMapping("/export")
    public void export(HttpServletResponse response, AnaSection anaSection) {
        List<AnaSection> list = anaSectionService.selectAnaSectionList(anaSection);
        ExcelUtil<AnaSection> util = new ExcelUtil<>(AnaSection.class);
        util.exportExcel(response, list, "切片数据");
    }

    /**
     * 获取切片详细信息
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:query')")
    @GetMapping(value = "/{id}")
    public AjaxResult getInfo(@PathVariable("id") Long id) {
        return success(anaSectionService.selectAnaSectionById(id));
    }

    /**
     * 新增切片
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:add')")
    @Log(title = "切片", businessType = BusinessType.INSERT)
    @PostMapping
    public AjaxResult add(@RequestBody AnaSection anaSection) {
        return toAjax(anaSectionService.insertAnaSection(anaSection));
    }

    /**
     * 修改切片
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:edit')")
    @Log(title = "切片", businessType = BusinessType.UPDATE)
    @PutMapping
    public AjaxResult edit(@RequestBody AnaSection anaSection) {
        return toAjax(anaSectionService.updateAnaSection(anaSection));
    }

    /**
     * 删除切片
     */
    @PreAuthorize("@ss.hasPermi('annotation:section:remove')")
    @Log(title = "切片", businessType = BusinessType.DELETE)
    @DeleteMapping("/{ids}")
    public AjaxResult remove(@PathVariable Long[] ids) {
        return toAjax(anaSectionService.deleteAnaSectionByIds(ids));
    }


    @PermissionCheck
    @PostMapping("reIndexesBatch")
    public AjaxResult reIndexesBatch(@RequestBody List<AnaSection> sections, HttpServletRequest request) {
        SqlSession sqlSession = null;
        try {
            sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            sqlSessionFactory.getConfiguration().setUseGeneratedKeys(true);
            AnaSectionMapper anaSectionMapper = sqlSession.getMapper(AnaSectionMapper.class);

            //删除无效项目
            List<AnaSectionSqlCon> anaSectionSqlCons = new ArrayList<>();
            for(AnaSection anaSection:sections){
                boolean isHave = false;
                for(AnaSectionSqlCon anaSectionSqlCon:anaSectionSqlCons){
                    if(Objects.equals(anaSectionSqlCon.getDataset(), anaSection.getDataset()) && Objects.equals(anaSectionSqlCon.getPathologyNumber(), anaSection.getPathologyNumber())){
                        anaSectionSqlCon.getUrls().add(anaSection.getUrl());
                        isHave = true;
                        break;
                    }
                }
                if(!isHave){
                    AnaSectionSqlCon anaSectionSqlCon = new AnaSectionSqlCon();
                    anaSectionSqlCon.setUrls(new ArrayList<>());
                    anaSectionSqlCon.setDataset(anaSection.getDataset());
                    anaSectionSqlCon.setPathologyNumber(anaSection.getPathologyNumber());
                    anaSectionSqlCon.getUrls().add(anaSection.getUrl());
                    anaSectionSqlCons.add(anaSectionSqlCon);
                }
            }
            anaSectionSqlCons.forEach(anaSectionMapper::deleteAnaSectionByDatasetAndUrls);
            sections.forEach(anaSectionMapper::insertAnaSectionByDataset);
            sqlSession.commit();
            sqlSession.clearCache();
            List<AnaAnnotation> anaAnnotations = new ArrayList<>();
            for (AnaSection anaSection : sections) {
                if( anaSection.getAnaAnnotations()==null)continue;
                anaSection.getAnaAnnotations().forEach(e -> e.setSectionId(anaSection.getId()));
                anaAnnotations.addAll(anaSection.getAnaAnnotations());
            }
            sqlSession.close();
            sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            AnaAnnotationMapper anaAnnotationMapper = sqlSession.getMapper(AnaAnnotationMapper.class);
            anaAnnotations.forEach(anaAnnotationMapper::insertOrUpdateAnaAnnotation);
            sqlSession.commit();
            sqlSession.clearCache();
            return success();
        }
        catch (Exception e) {
            return error("添加失败"+e.getMessage());
        }finally {
            if(sqlSession!=null){
                sqlSession.clearCache();
                sqlSession.close();
            }

        }
    }
    @PermissionCheck
    @PostMapping("addBatch")
    public AjaxResult addBatch(@RequestBody List<AnaSection> sections, HttpServletRequest request) {
        try {
            SqlSession sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            sqlSessionFactory.getConfiguration().setUseGeneratedKeys(true);
            AnaSectionMapper anaSectionMapper = sqlSession.getMapper(AnaSectionMapper.class);
            sections.forEach(anaSectionMapper::insertAnaSectionByDataset);
            sqlSession.commit();
            sqlSession.clearCache();
            List<AnaAnnotation> anaAnnotations = new ArrayList<>();
            for (AnaSection anaSection : sections) {
                if( anaSection.getAnaAnnotations()==null)continue;
                anaSection.getAnaAnnotations().forEach(e -> e.setSectionId(anaSection.getId()));
                anaAnnotations.addAll(anaSection.getAnaAnnotations());
            }
            sqlSession = sqlSessionFactory.openSession(ExecutorType.BATCH, false);
            AnaAnnotationMapper anaAnnotationMapper = sqlSession.getMapper(AnaAnnotationMapper.class);
            anaAnnotations.forEach(anaAnnotationMapper::insertAnaAnnotation);
            sqlSession.commit();
            sqlSession.clearCache();
            return success();
        }
        catch (Exception e) {
            return error("添加失败"+e.getMessage());
        }
    }
}
