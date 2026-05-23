package com.ruoyi.system.service;

import java.util.List;

import com.baomidou.mybatisplus.extension.service.IService;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.system.domain.AnaAnnotation;
import com.ruoyi.system.domain.dto.AnaAnnotationDto;
import com.ruoyi.system.domain.dto.AnaAnnotationParam;
import com.ruoyi.system.domain.dto.AnaParam;


public interface IAnaAnnotationService extends IService<AnaAnnotation> {
    /**
     * 查询标记
     *
     * @param id 标记主键
     * @return 标记
     */
    public AnaAnnotation selectAnaAnnotationById(Long id);

    /**
     * 查询标记列表
     *
     * @param anaAnnotation 标记
     * @return 标记集合
     */
    public List<AnaAnnotation> selectAnaAnnotationList(AnaAnnotation anaAnnotation);

    /**
     * 新增标记
     *
     * @param anaAnnotation 标记
     * @return 结果
     */
    public int insertAnaAnnotation(AnaAnnotation anaAnnotation);

    /**
     * 修改标记
     *
     * @param anaAnnotation 标记
     * @return 结果
     */
    public int updateAnaAnnotation(AnaAnnotation anaAnnotation);

    /**
     * 批量删除标记
     *
     * @param ids 需要删除的标记主键集合
     * @return 结果
     */
    public int deleteAnaAnnotationByIds(List<Long> ids);

    /**
     * 删除标记信息
     *
     * @param id 标记主键
     * @return 结果
     */
    public int deleteAnaAnnotationById(Long id);

    AjaxResult saveList(AnaParam param);
}
